"""P2-T2d fixture kelp_edge/cases.npz + PROVENANCE.json (MERGE_SPEC v1.28 F-E as amended by P2-T1e, D-057 / D-058). Oracle env only.

  orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_edge.py [--out-dir DIR]

Unmodified KELP; helpers in oracle/p2_common.py (mesh setup, payload, step call). Three steps from t = 0 (payload of
t = 0, 1200, 2400 s), same step call as F-P. Cases are labelled by KELP's outcome where the contract says so. The S3
sweep (D-058) is the candidate family of the P2-T2c search, re-run here (the start is not hard-coded); its replica of
nemo_cgrid3d_step's stage loop uses KELP functions only. Self-checks stop the script (assert). No fork code is imported.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p2_common as C  # noqa: E402

SELF = os.path.abspath(__file__)
COMMON = os.path.join(os.path.dirname(SELF), "p2_common.py")
SEED = 20131001
DT = C.DT
FRACS = np.round(np.arange(0.8, 1.2001, 0.01), 2)
A_LIST = np.array([0.1, 0.3, 0.5, 0.7, 0.9])
EPS = 1e-4
DESIGN_F = [0.05, 0.2, 0.45, 0.9, 1.1]
DESIGN_Z = [10.0, 300.0]
P2T2C_CASE = dict(edge="W", j=127, i=1, k=4, lon=-101.0408590090663, lat=-20.42011585235596, z=5.10017395292553)


def erode(mask, r):
    """True where mask is True in the whole (2r+1)^2 neighbourhood (outside the array counts as False)."""
    ny, nx = mask.shape
    out = mask.copy()
    pad = np.zeros((ny + 2 * r, nx + 2 * r), bool)
    pad[r:r + ny, r:r + nx] = mask
    for dj in range(-r, r + 1):
        for di in range(-r, r + 1):
            out &= pad[r + dj:r + dj + ny, r + di:r + di + nx]
    return out


def jc(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=f"{C.G}/p2/kelp_edge")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    t_start = time.time()
    import xarray as xr
    import kelp.numerics.integrators as I
    from kelp.core.geometry import METERS_PER_DEG_LAT as M, clamp_lat, wrap_lon
    from kelp.core.mesh import find_containing_elements, find_nearest_nodes
    from kelp.core.particles import ParticleStatus
    from kelp.core.release import activate_released, build_release_state
    from kelp.numerics.nemo_cgrid import _BUTCHER, _level_coord, interp_nemo_cgrid3d

    S = C.setup()
    mesh, ny, nx = S.mesh, S.ny, S.nx
    assert (ny, nx) == (390, 373)
    checks = {}
    clarifications = []
    rng = np.random.default_rng(SEED)

    # ------------------------------------------------------------------ mesh arrays (KELP object + derived mesh file)
    nlev = np.asarray(mesh._nemo_cgrid_nlev_raster)
    ej = np.asarray(mesh._nemo_cgrid_elem_ji).astype(np.int64)
    cor = np.asarray(mesh._nemo_cgrid_corners)
    n_wet = int((nlev > 0).sum())
    clon = np.asarray(mesh.nodes_lon[cor], np.float64)
    clat = np.asarray(mesh.nodes_lat[cor], np.float64)
    zw = np.asarray(mesh._nemo_cgrid_zw)
    e3b = np.asarray(mesh._nemo_cgrid_e3b)
    wet = nlev > 0
    eidx = -np.ones((ny, nx), np.int64)
    eidx[ej[:, 0], ej[:, 1]] = np.arange(len(ej))
    Hcol = np.zeros((ny, nx))
    jj_, ii_ = np.nonzero(wet)
    Hcol[jj_, ii_] = zw[nlev[jj_, ii_] - 1] + e3b[jj_ * nx + ii_]
    md = xr.open_dataset(C.MESH)
    glamt, gphit = md["glamt"].values, md["gphit"].values
    glamf, gphif = md["glamf"].values, md["gphif"].values
    e3t_0, e3t_1d, mbathy = md["e3t_0"].values, md["e3t_1d"].values, md["mbathy"].values.astype(np.int64)
    md.close()
    # H of the true floor from the derived mesh file (v1.5 W6) equals KELP's zw + e3b on wet columns
    zw_f = np.concatenate([[0.0], np.cumsum(e3t_1d)])
    kb_f = np.clip(mbathy - 1, 0, None)
    jg, ig = np.indices(mbathy.shape)
    H_file = np.where(mbathy >= 1, zw_f[kb_f] + e3t_0[kb_f, jg, ig], 0.0)
    checks["H_kelp_vs_mesh_file"] = dict(max_abs_diff_m=float(np.abs(H_file[wet] - Hcol[wet]).max()))
    assert checks["H_kelp_vs_mesh_file"]["max_abs_diff_m"] < 1e-3

    cache0 = C.new_cache(S)
    vel0, vnext0, dtn0, rec0 = C.payload(S, cache0, 0.0)
    assert rec0["idx_vel"] == 0 and rec0["idx_vel_next"] == 1 and rec0["dt_to_next"] == 86400.0

    def run_step(lon, lat, z):
        return C.step(S, C.make_state(lon, lat, z), vel0, vnext0, dtn0)

    def pos(e, u, v):
        L, A = clon[e], clat[e]
        lo = (1 - v) * ((1 - u) * L[:, 0] + u * L[:, 1]) + v * ((1 - u) * L[:, 3] + u * L[:, 2])
        la = (1 - v) * ((1 - u) * A[:, 0] + u * A[:, 1]) + v * ((1 - u) * A[:, 3] + u * A[:, 2])
        return lo, la

    def zmid(j, i, k):
        c = j * nx + i
        top = zw[k]
        bot = np.where(k == nlev[j, i] - 1, top + e3b[c], zw[k + 1])
        return 0.5 * (top + bot)

    def trace(lon, lat, z):
        """Replica of nemo_cgrid3d_step's stage loop (KELP functions only): stage points, ok, end point, end containment."""
        state = C.make_state(lon, lat, z)
        a_, b_ = _BUTCHER["rk4"]
        stages = I._make_stage_vels(vel0, vnext0, dtn0, DT, a_)
        ok = state.alive_mask.copy()
        nn0 = find_nearest_nodes(mesh, state.lon, state.lat)
        e0, ok0 = find_containing_elements(mesh, state.lon, state.lat, nn0)
        s0 = _level_coord(mesh, e0, ok0, z=state.z)
        ks, pts = [], []
        for n, sv in enumerate(stages):
            if n:
                lo = wrap_lon(state.lon + a_[n] * ks[-1][0])
                la = clamp_lat(state.lat + a_[n] * ks[-1][1])
                s = s0 + a_[n] * ks[-1][2]
            else:
                lo, la, s = state.lon, state.lat, s0
            U, V, W, ok_n = interp_nemo_cgrid3d(lo, la, s, ok, mesh, sv, nn0 if n == 0 else find_nearest_nodes(mesh, lo, la),
                                                1.0, elems=np.where(ok0, e0, -1) if n == 0 else None)
            ok = ok & ok_n
            pts.append((lo, la))
            ks.append((DT * U / I._z0(la), DT * V / M, DT * W))
        d = [sum(bn * k[c] for bn, k in zip(b_, ks)) for c in range(3)]
        lon_e = wrap_lon(state.lon + d[0])
        lat_e = clamp_lat(state.lat + d[1])
        nn = find_nearest_nodes(mesh, lon_e, lat_e)
        _, ind = find_containing_elements(mesh, lon_e, lat_e, nn)
        return pts, ok, lon_e, lat_e, ind

    def margin_m(edge, plon, plat, e, literal=False):
        """Signed perpendicular distance (m, positive inside) of points from the element's open-edge line in the local plane
        x = (lon - lon_ref)*M*cos(deg2rad(lat of the point)), y = lat*M, lon_ref = the element's SW corner longitude
        (clarification D-054: the contract's x = lon*M*cos(...) without the translation lon_ref gives metre-sized errors
        at lon -101 because cos varies along the edge; literal=True evaluates the contract text as written)."""
        ref = 0.0 if literal else clon[e][0]
        qa, qb = {"S": (0, 1), "N": (3, 2), "W": (0, 3)}[edge]
        P = np.array([[(clon[e][q] - ref) * M * np.cos(np.deg2rad(clat[e][q])), clat[e][q] * M] for q in range(4)])
        A, B = P[qa], P[qb]
        cen = P.mean(axis=0)
        ab = B - A
        nrm = np.array([-ab[1], ab[0]]) / np.hypot(*ab)
        if np.dot(cen - A, nrm) < 0:
            nrm = -nrm
        px = (np.asarray(plon) - ref) * M * np.cos(np.deg2rad(np.asarray(plat)))
        py = np.asarray(plat) * M
        return (px - A[0]) * nrm[0] + (py - A[1]) * nrm[1]

    # T points: KELP's element of each T point
    tj, ti = np.nonzero(wet)
    tlon, tlat = glamt[tj, ti], gphit[tj, ti]
    nnT = find_nearest_nodes(mesh, tlon, tlat)
    eT, inT = find_containing_elements(mesh, tlon, tlat, nnT)
    T_ok = inT & (eT == eidx[tj, ti])
    checks["T_points_in_own_element"] = dict(n_wet=int(wet.sum()), n_T_point_in_own_element=int(T_ok.sum()))
    T_ok_raster = np.zeros((ny, nx), bool)
    T_ok_raster[tj[T_ok], ti[T_ok]] = True

    # ------------------------------------------------------------------ case registry
    cases = []  # dicts: name, row (None = by outcome), lon, lat, z, release_step, status0, info

    def add(name, row, lon, lat, z, info, release_step=-1, status0=1):
        assert len(name) <= 32, name
        cases.append(dict(name=name, row=row, lon=float(lon), lat=float(lat), z=float(z), release_step=int(release_step),
                          status0=int(status0), info=info))

    # ------------------------------------------------------------------ S1: 3 interior wet points at 300 m
    deep = wet & (Hcol > 320.0)
    cand1 = erode(deep, 4) & T_ok_raster & erode(wet, 6)
    cj, ci = np.nonzero(cand1)
    assert cj.size >= 20
    pick = np.sort(rng.choice(cj.size, 3, replace=False))
    for n, p in enumerate(pick):
        j, i = int(cj[p]), int(ci[p])
        add(f"s1_interior_{n}", "S1", glamt[j, i], gphit[j, i], 300.0,
            dict(rule="S1: interior wet T point at 300 m (all 8+ neighbours wet and deeper than 320 m)", j=j, i=i, H_m=float(Hcol[j, i])))

    # ------------------------------------------------------------------ S5 candidates (D-057 (1))
    prov0 = json.load(open("/home/danliba/data/derived/p0/PROVENANCE.json"))
    sl = prov0["slices"]["peru"]
    R = []
    for r in prov0["crop_rule4_landed"]:
        jr, ir = r["j0"] - sl["ys"], r["i0"] - sl["xs"]
        assert ir == nx - 1, r
        R.append(int(jr))
    R = sorted(R)
    excl = np.zeros((ny, nx), bool)
    for jr in R:
        for j in (jr - 1, jr, jr + 1):
            if 0 <= j < ny:
                excl[j, nx - 2:] = True
    assert excl[111, 371], "artefact column (111, 371) must be excluded"
    out0 = run_step(tlon, tlat, np.zeros(tlon.size))  # step from the surface: w diag = KELP W at interface 0 (m/s, + down)
    w0 = np.full((ny, nx), np.nan)
    w0[tj, ti] = np.asarray(out0.w)
    ok0m = T_ok_raster & np.isfinite(w0)
    cand5 = ok0m & (w0 < 0.0) & ~excl
    s5j, s5i = np.nonzero(cand5)
    order = np.lexsort((s5i, s5j, w0[s5j, s5i]))
    top5 = [(int(s5j[o]), int(s5i[o])) for o in order[:5]]
    assert len(top5) == 5
    checks["S5"] = dict(R_crop_local_rows=R, excluded_cells=int(excl.sum()), n_upward_w0_columns=int(((w0 < 0) & ok0m).sum()),
                        n_candidates_after_exclusion=int(cand5.sum()), min_w0_all=float(np.nanmin(w0)),
                        min_w0_candidates=float(w0[cand5].min()), artefact_111_371_w0=float(w0[111, 371]),
                        top5=[dict(j=j, i=i, w0=float(w0[j, i])) for j, i in top5])
    for (j, i) in top5:
        for f in (0.25, 0.5, 0.9):
            add(f"s5_j{j}_i{i}_f{f}", None, glamt[j, i], gphit[j, i], f * abs(w0[j, i]) * DT,
                dict(rule="S5: T point, z0 = f*|w[0]|*dt (D-057 (1)); row by KELP outcome", cls="s5", j=j, i=i, f=f,
                     w0_m_s=float(w0[j, i])))

    # ------------------------------------------------------------------ designed open-edge cases (S2 / S3 / S8) + skip rule
    edge_elems = {"S": [(1, i) for i in range(nx) if wet[1, i]],
                  "N": [(ny - 1, i) for i in range(nx) if wet[ny - 1, i]],
                  "W": [(j, 1) for j in range(ny) if wet[j, 1]]}
    # KELP element order = np.nonzero order (row-major): rows for S/N ascending i, column for W ascending j
    for nm in "SNW":
        eids = [int(eidx[j, i]) for j, i in edge_elems[nm]]
        assert eids == sorted(eids)

    def probe_pos(nm, e, a_):
        if nm == "S":
            u_, v_ = a_, np.full(a_.shape, EPS)
        elif nm == "N":
            u_, v_ = a_, np.full(a_.shape, 1 - EPS)
        else:
            u_, v_ = np.full(a_.shape, EPS), a_
        return pos(e, u_, v_)

    def vn_of(nm, o):
        return {"S": -np.asarray(o.v), "N": np.asarray(o.v), "W": -np.asarray(o.u)}[nm]

    def cand_pos(nm, lo, la, vn, f):
        d = f * DT * vn
        if nm == "S":
            return lo, la + d / M
        if nm == "N":
            return lo, la - d / M
        return lo + d / (M * np.cos(np.deg2rad(la))), la

    skipped = []
    design_info = {}
    for nm in "SNW":
        for zd in DESIGN_Z:
            el = [(j, i) for j, i in edge_elems[nm] if zd < Hcol[j, i]]
            e = np.array([eidx[j, i] for j, i in el], np.int64)
            lo, la = probe_pos(nm, e, np.full(e.shape, 0.5))
            o = run_step(lo, la, np.full(e.shape, zd))
            vn = vn_of(nm, o)
            nout = int((vn > 0).sum())
            design_info[f"{nm}_{int(zd)}"] = dict(n_wet_edge_elements=len(edge_elems[nm]), n_tested=len(el), n_outflow=nout)
            if nout == 0:
                skipped.append(dict(edge=nm, z_m=zd, n_edge_elements=len(el), n_outflow=0))
                continue
            b = int(np.argmax(np.where(vn > 0, vn, -np.inf)))  # first maximum = smaller element order
            j, i = el[b]
            for f in DESIGN_F:
                l2, a2 = cand_pos(nm, lo[b:b + 1], la[b:b + 1], vn[b:b + 1], f)
                add(f"ed_{nm}{int(zd)}_f{f}", None, l2[0], a2[0], zd,
                    dict(rule="S2/S3/S8: f*dt*vn inward of the probe (a = 0.5, 1e-4 inside) at the edge element with the "
                              "largest outward normal velocity at this depth", cls="edge", edge=nm, j=int(j), i=int(i), f=f,
                         vn_m_s=float(vn[b]), z_m=zd))
    checks["designed_edge"] = design_info

    # ------------------------------------------------------------------ S8 wall: last wet column before the rule-4 wall
    wall = []
    for jr in R:
        j, i = jr, nx - 2
        if wet[j, i]:
            nl = int(nlev[j, i])
            kk = np.arange(nl)
            e = np.full(nl, eidx[j, i])
            lo, la = pos(e, np.full(nl, 0.9), np.full(nl, 0.5))
            zz = zmid(np.full(nl, j), np.full(nl, i), kk)
            o = run_step(lo, la, zz)
            b_ = int(np.argmax(np.asarray(o.u)))  # level with the largest eastward u (first maximum)
            wall.append((float(o.u[b_]), j, i, float(lo[b_]), float(la[b_]), float(zz[b_]), int(b_)))
    wall_pos = sorted([w for w in wall if w[0] > 0], key=lambda w: (-w[0], w[1]))
    assert len(wall_pos) >= 2, wall
    for n, (u_, j, i, lo, la, zd, kq) in enumerate(wall_pos[:2]):
        add(f"s8_wall_{n}", "S8", lo, la, zd,
            dict(rule="S8 wall: last wet column (nx-2) next to a rule-4 column, (0.9, 0.5) of the element, the level of the "
                      "largest eastward u (mid-depth)", j=j, i=i, k=kq, u_m_s=u_))
    checks["wall_candidates"] = [dict(j=w[1], i=w[2], u=w[0], z=w[5]) for w in wall]

    # ------------------------------------------------------------------ S6: 1 m above the true floor
    # partial / full bottom cell from the derived mesh file; w at interface nlev-1 = KELP continuity+residual W (ds/dt, + down)
    s_if = (nlev[tj, ti] - 1).astype(np.float64)
    Uq, Vq, Wq, okq = interp_nemo_cgrid3d(tlon, tlat, s_if, np.ones(tlon.size, bool), mesh, vel0, nnT, 1.0, elems=None)
    wif = np.full((ny, nx), np.nan)
    wif[tj, ti] = Wq
    kbm = np.clip(nlev - 1, 0, None)
    e3b_r = e3b.reshape(ny, nx)
    e3t1_at = e3t_1d[kbm]
    partial = wet & (e3b_r < e3t1_at - 1e-6)
    full = wet & (np.abs(e3b_r - e3t1_at) <= 1e-6)
    inter = erode(wet, 3) & T_ok_raster & np.isfinite(wif) & (wif > 0) & (Hcol > 2.0)
    pj_, pi_ = np.nonzero(inter & partial)
    fj_, fi_ = np.nonzero(inter & full)
    assert pj_.size >= 3 and fj_.size >= 2, (pj_.size, fj_.size)
    sp = np.sort(rng.choice(pj_.size, 3, replace=False))
    sf = np.sort(rng.choice(fj_.size, 2, replace=False))
    for kind, js, is_, sel in (("partial", pj_, pi_, sp), ("full", fj_, fi_, sf)):
        for n, p in enumerate(sel):
            j, i = int(js[p]), int(is_[p])
            add(f"s6_{kind}_{n}", "S6", glamt[j, i], gphit[j, i], Hcol[j, i] - 1.0,
                dict(rule="S6: T point 1 m above the true floor, w > 0 (down) at interface nlev-1", kind=kind, j=j, i=i,
                     nlev=int(nlev[j, i]), H_m=float(Hcol[j, i]), e3b_m=float(e3b_r[j, i]), w_if_levels_per_s=float(wif[j, i])))
    checks["S6"] = dict(n_partial_candidates=int(pj_.size), n_full_candidates=int(fj_.size))

    # ------------------------------------------------------------------ S7: ring centres and inland points
    ring = ej[n_wet:]
    ring_e = np.arange(n_wet, len(ej))
    rlo, rla = pos(ring_e, np.full(ring_e.size, 0.5), np.full(ring_e.size, 0.5))
    nnr = find_nearest_nodes(mesh, rlo, rla)
    er, inr = find_containing_elements(mesh, rlo, rla, nnr)
    good = inr & (er == ring_e) & (ring[:, 0] >= 2) & (ring[:, 0] <= ny - 3) & (ring[:, 1] >= 2) & (ring[:, 1] <= nx - 3)
    gi = np.flatnonzero(good)
    assert gi.size >= 3
    for n, p in enumerate(np.sort(rng.choice(gi, 3, replace=False))):
        add(f"s7_ring_{n}", "S7", rlo[p], rla[p], 5.0,
            dict(rule="S7: centre (0.5, 0.5) of a dry-ring element at 5 m", cls="ring", j=int(ring[p, 0]), i=int(ring[p, 1])))
    has_el = eidx >= 0
    inland = (~has_el) & erode(~has_el, 3) & (np.arange(ny)[:, None] >= 3) & (np.arange(ny)[:, None] <= ny - 4) & \
        (np.arange(nx)[None, :] >= 3) & (np.arange(nx)[None, :] <= nx - 4)
    dj_, di_ = np.nonzero(inland)
    assert dj_.size >= 2
    ilo, ila = glamt[dj_, di_], gphit[dj_, di_]
    nni = find_nearest_nodes(mesh, ilo, ila)
    ei, ini = find_containing_elements(mesh, ilo, ila, nni)
    gi2 = np.flatnonzero(~ini)
    assert gi2.size >= 2
    for n, p in enumerate(np.sort(rng.choice(gi2, 2, replace=False))):
        add(f"s7_inland_{n}", "S7", ilo[p], ila[p], 5.0,
            dict(rule="S7: T point of a land cell with no element within 3 cells (in no element), 5 m", cls="inland",
                 j=int(dj_[p]), i=int(di_[p])))
    checks["S7"] = dict(n_ring_elements=int(ring.shape[0]), n_ring_candidates=int(gi.size), n_inland_candidates=int(gi2.size))

    # ------------------------------------------------------------------ S9: shared edges, nodes, R-007 point and lower node
    r = C.r007()
    r.pop("glamf")
    r.pop("gphif")
    deep300 = wet & (Hcol > 310.0)
    ok4 = erode(deep300, 2)  # T(j, i) with all T within 2 cells wet at 300 m
    nodes_pool = [(j, i) for j, i in zip(*np.nonzero(ok4)) if 3 <= j <= ny - 4 and 3 <= i <= nx - 4]
    # node F(j, i) touches T(j, i), T(j, i+1), T(j+1, i), T(j+1, i+1) (v1.1)
    assert len(nodes_pool) >= 50
    sel = np.sort(rng.choice(len(nodes_pool), 6, replace=False))
    sel = [nodes_pool[s] for s in sel]
    for n, (j, i) in enumerate(sel[:3]):
        add(f"s9_node_{n}", "S9", glamf[j, i], gphif[j, i], 300.0,
            dict(rule="S9: exactly on node F(j, i) (bitwise glamf / gphif), 300 m", cls="node", F_j=int(j), F_i=int(i)))
    kinds = ["v", "v", "h"]
    for n, (j, i) in enumerate(sel[3:6]):
        if kinds[n] == "v":  # vertical edge F(j-1, i)-F(j, i), between T(j, i) and T(j, i+1)
            assert glamf[j, i] == glamf[0, i]
            lo, la = float(glamf[j, i]), (float(gphif[j - 1, i]) + float(gphif[j, i])) / 2.0
        else:  # horizontal edge F(j, i-1)-F(j, i), between T(j, i) and T(j+1, i)
            assert gphif[j, i] == gphif[j, 0]
            lo, la = (float(glamf[j, i - 1]) + float(glamf[j, i])) / 2.0, float(gphif[j, i])
        add(f"s9_edge_{kinds[n]}{n}", "S9", lo, la, 300.0,
            dict(rule="S9: midpoint of a shared element edge (one coordinate bitwise a node value), 300 m", cls="edge_mid",
                 kind=kinds[n], j=int(j), i=int(i)))
    add("s9_r007_point", "S9", r["x"], r["y"], 300.0,
        dict(rule="v1.12 R-007 edge point", cls="r007", j_star=r["j_star"], x=r["x"], y=r["y"]))
    add("s9_r007_lower_node", "S9", r["x"], r["node_lat"], 300.0,
        dict(rule="lower node (x, gphif[j*-1, 256]) of the R-007 edge, 300 m", cls="r007_node", j_star=r["j_star"]))

    # ------------------------------------------------------------------ S10: delayed release at step 2
    rest = [(j, i) for j, i in zip(*np.nonzero(cand1)) if (int(j), int(i)) not in [(c["info"]["j"], c["info"]["i"]) for c in cases if c["row"] == "S1"]]
    sel10 = [rest[s] for s in np.sort(rng.choice(len(rest), 2, replace=False))]
    rs_state = build_release_state(np.array([glamt[j, i] for j, i in sel10]), np.array([gphit[j, i] for j, i in sel10]),
                                   np.array([300.0, 300.0]), release_sec=np.array([2 * DT, 2 * DT]), dt=DT)
    assert (rs_state.status == ParticleStatus.NOT_RELEASED).all() and list(rs_state.release_step) == [2, 2]
    for n, (j, i) in enumerate(sel10):
        add(f"s10_release2_{n}", "S10", rs_state.lon[n], rs_state.lat[n], rs_state.z[n],
            dict(rule="S10: interior T point at 300 m, release_step 2 (build_release_state / activate_released)", j=int(j), i=int(i)),
            release_step=int(rs_state.release_step[n]), status0=int(rs_state.status[n]))

    # ------------------------------------------------------------------ S3 sweep (D-058)
    sweep = {}
    kept = {}  # (edge, probe_idx, n) -> record
    sweep_info = dict(per_edge={}, kept=[])
    s3_all = []
    counts_total = {}
    t_sw = time.time()
    for nm in "SNW":
        Ls = edge_elems[nm]
        Es, As, Ks, Js, Is = [], [], [], [], []
        for (j, i) in Ls:
            nl = int(nlev[j, i])
            for av in A_LIST:
                Es.append(np.full(nl, eidx[j, i]))
                As.append(np.full(nl, av))
                Ks.append(np.arange(nl))
                Js.append(np.full(nl, j))
                Is.append(np.full(nl, i))
        E_, A_, K_, J_, I_ = (np.concatenate(x) for x in (Es, As, Ks, Js, Is))
        lo, la = probe_pos(nm, E_, A_)
        z = zmid(J_, I_, K_)
        pr = run_step(lo, la, z)
        vn_all = vn_of(nm, pr)
        sel_p = np.flatnonzero(vn_all > 0)
        n_probes, n_out = int(E_.size), int(sel_p.size)
        cnt = {"alive_10": 0, "s2_31": 0, "s3_32": 0, "other": 0}
        first31, first10 = [], []
        CHP = 8000
        for c0 in range(0, sel_p.size, CHP):
            ps = sel_p[c0:c0 + CHP]
            nf = FRACS.size
            plo, pla, pz, pvn = (np.repeat(x[ps], nf) for x in (lo, la, z, vn_all))
            ff = np.tile(FRACS, ps.size)
            l2, a2 = cand_pos(nm, plo, pla, pvn, ff)
            out = run_step(l2, a2, pz)
            st = np.asarray(out.status)
            fr = np.asarray(out.failure_reason)
            pts, okr, lone, late, ind = trace(l2, a2, pz)
            ok_end = okr & ind
            assert np.array_equal(st == ParticleStatus.OUTSIDE, ~ok_end), "replica status mismatch"
            assert np.array_equal((st == 3) & (fr == 2), okr & ~ind), "replica (3,2) set mismatch"
            assert np.array_equal(np.asarray(out.lon)[ok_end], lone[ok_end]) and np.array_equal(np.asarray(out.lat)[ok_end], late[ok_end]), \
                "replica end point != rk4_step bitwise"
            is31 = (st == 3) & (fr == 1)
            is32 = (st == 3) & (fr == 2)
            is10 = (st == 1) & (fr == 0)
            cnt["alive_10"] += int(is10.sum())
            cnt["s2_31"] += int(is31.sum())
            cnt["s3_32"] += int(is32.sum())
            cnt["other"] += int((~(is31 | is32 | is10)).sum())
            base = c0 * nf  # candidate index within the edge sweep = (probe rank) * nf + n
            for lab, arr, first in (("s2", is31, first31), ("alive", is10, first10)):
                if len(first) < 2:
                    for q in np.flatnonzero(arr)[:2 - len(first)]:
                        first.append(base + int(q))
            for q in np.flatnonzero(is32):
                gq = base + int(q)
                p = int(ps[q // nf])
                n = int(q % nf)
                s3_all.append(dict(edge=nm, probe=p, n=n, rank=gq, lon=float(l2[q]), lat=float(a2[q]), z=float(pz[q]),
                                   stage4=(float(pts[3][0][q]), float(pts[3][1][q])), end=(float(lone[q]), float(late[q]))))
        counts_total[nm] = cnt
        sweep_info["per_edge"][nm] = dict(n_edge_elements=len(Ls), n_probes=n_probes, n_outflow_probes=n_out,
                                          n_candidates=n_out * int(FRACS.size), outcomes=cnt)
        sweep[nm] = dict(E=E_, A=A_, K=K_, J=J_, I=I_, lo=lo, la=la, z=z, vn=vn_all, sel=sel_p, first31=first31, first10=first10)
        print(nm, "sweep", n_probes, n_out, cnt, round(time.time() - t_sw, 1), flush=True)
    assert all(v["other"] == 0 for v in counts_total.values()), counts_total
    nf = FRACS.size

    def sweep_record(nm, rank, tag):
        sw = sweep[nm]
        pidx = sw["sel"][rank // nf]
        n = rank % nf
        return dict(edge=nm, probe=int(pidx), n=int(n), f=float(FRACS[n]), tag=tag)

    keep = {}
    for nm in "SNW":
        for rank in sweep[nm]["first31"]:
            keep.setdefault((nm, rank), []).append("first_s2")
        for rank in sweep[nm]["first10"]:
            keep.setdefault((nm, rank), []).append("first_alive")
    for c in s3_all:
        keep.setdefault((c["edge"], c["rank"]), []).append("s3")
        # f-neighbours of the same probe (same element, a, k)
        for dn in (-1, 1):
            if 0 <= c["n"] + dn < nf:
                keep.setdefault((c["edge"], c["rank"] + dn), []).append(f"f_neighbour_{dn:+d}_of_rank_{c['rank']}")
    # ordering: edge S, N, W, then sweep order (rank)
    for (nm, rank) in sorted(keep, key=lambda k: ("SNW".index(k[0]), k[1])):
        sw = sweep[nm]
        pidx = int(sw["sel"][rank // nf])
        n = int(rank % nf)
        f = float(FRACS[n])
        l2, a2 = cand_pos(nm, sw["lo"][pidx:pidx + 1], sw["la"][pidx:pidx + 1], sw["vn"][pidx:pidx + 1], f)
        j, i, k_ = int(sw["J"][pidx]), int(sw["I"][pidx]), int(sw["K"][pidx])
        av = float(sw["A"][pidx])
        add(f"sw_{nm}_j{j}_i{i}_a{av}_k{k_}_f{f:.2f}", None, l2[0], a2[0], sw["z"][pidx],
            dict(rule="S3 sweep candidate (D-058), row by step-1 codes", cls="sweep", edge=nm, j=j, i=i, a=av, k=k_, f=f,
                 vn_m_s=float(sw["vn"][pidx]), why=keep[(nm, rank)], probe_lon=float(sw["lo"][pidx]), probe_lat=float(sw["la"][pidx])))
    # margins of the (3, 2) candidates
    s3_info = []
    for c in s3_all:
        sw = sweep[c["edge"]]
        pidx = c["probe"]
        e = int(sw["E"][pidx])
        m4 = float(margin_m(c["edge"], [c["stage4"][0]], [c["stage4"][1]], e)[0])
        me = float(margin_m(c["edge"], [c["end"][0]], [c["end"][1]], e)[0])
        m4l = float(margin_m(c["edge"], [c["stage4"][0]], [c["stage4"][1]], e, literal=True)[0])
        mel = float(margin_m(c["edge"], [c["end"][0]], [c["end"][1]], e, literal=True)[0])
        s3_info.append(dict(margin_k4_literal_m=m4l, margin_end_literal_m=mel, edge=c["edge"], j=int(sw["J"][pidx]), i=int(sw["I"][pidx]), a=float(sw["A"][pidx]), k=int(sw["K"][pidx]),
                            f=float(FRACS[c["n"]]), vn_m_s=float(sw["vn"][pidx]), start_lon=c["lon"], start_lat=c["lat"],
                            start_z=c["z"], margin_k4_m=m4, margin_end_m=me))
    sweep_info["s3_cases"] = s3_info
    sweep_info["candidate_rule"] = "v1.28 F-E S3 sweep: a in {0.1..0.9}, every wet level, f = round(0.80 + 0.01 n, 2), n = 0..40"
    refound = [c for c in s3_info if c["edge"] == "W" and (c["j"], c["i"]) == (127, 1) and c["k"] == 4]
    sweep_info["p2t2c_case_refound"] = bool(refound)
    sweep_info["p2t2c_reference"] = P2T2C_CASE
    if refound:
        c = refound[0]
        sweep_info["p2t2c_start_difference"] = dict(dlon=c["start_lon"] - P2T2C_CASE["lon"], dlat=c["start_lat"] - P2T2C_CASE["lat"],
                                                    dz=c["start_z"] - P2T2C_CASE["z"])
    assert len(s3_info) >= 1, "no natural S3 case: report, the conductor decides (D-057 (3))"
    assert refound, f"sweep did not re-find the P2-T2c case: {s3_info}"

    # ------------------------------------------------------------------ run the 3 steps for all cases (+ S4 twins)
    # S4 twins: every case whose step 1 gives (OUTSIDE, ...) is repeated as row S4 (steps 2 and 3 are the frozen steps)
    def run3(lon0, lat0, z0, st0, rel):
        P = len(lon0)
        state = C.make_state(lon0, lat0, z0, status=st0)
        state = state.replace(release_step=np.asarray(rel, np.int32))
        cache = C.new_cache(S)
        L = np.zeros((P, 4)); A_ = np.zeros((P, 4)); Z = np.zeros((P, 4))
        St = np.zeros((P, 4), np.int32); Fr = np.zeros((P, 4), np.int8)
        L[:, 0], A_[:, 0], Z[:, 0], St[:, 0], Fr[:, 0] = lon0, lat0, z0, st0, 0
        recs = []
        for n in range(3):
            state = activate_released(state, n)
            vel, vnext, dtn, rec = C.payload(S, cache, n * DT)
            if rec["lerp"]:
                # clarification: the payload at t = 1200 s, 2400 s is KELP's blended LazyLerpField (alpha = t / 86400)
                pass
            recs.append(rec)
            state = C.step(S, state, vel, vnext, dtn)
            L[:, n + 1], A_[:, n + 1], Z[:, n + 1] = state.lon, state.lat, state.z
            St[:, n + 1], Fr[:, n + 1] = state.status, state.failure_reason
        return L, A_, Z, St, Fr, recs

    def arrays(cs):
        return (np.array([c["lon"] for c in cs]), np.array([c["lat"] for c in cs]), np.array([c["z"] for c in cs]),
                np.array([c["status0"] for c in cs], np.int32), np.array([c["release_step"] for c in cs], np.int64))

    lon0, lat0, z0, st0, rel0 = arrays(cases)
    L, A_, Z, St, Fr, recs = run3(lon0, lat0, z0, st0, rel0)
    # labels
    for q, c in enumerate(cases):
        if c["row"] is not None:
            continue
        codes1 = (int(St[q, 1]), int(Fr[q, 1]))
        if c["info"]["cls"] == "s5":
            alive_all = all((St[q, n], Fr[q, n]) == (1, 0) for n in range(1, 4))
            if alive_all and Z[q, 3] == 0.0:
                c["row"] = "S5"
            elif alive_all:
                c["row"] = "S1"
            else:
                c["row"] = {(3, 1): "S2", (3, 2): "S3"}.get(codes1, "S1")
        else:  # edge / sweep: step-1 codes
            c["row"] = {(3, 2): "S3", (3, 1): "S2", (1, 0): "S8"}[codes1]
        c["info"]["codes_step1"] = list(codes1)
    twins = []
    for q, c in enumerate(cases):
        if St[q, 1] == 3 and c["row"] in ("S2", "S3"):
            twins.append(dict(c, name=("s4_" + c["name"])[:32], row="S4", info=dict(c["info"], twin_of=c["name"],
                                                                                     rule="S4: twin of an S2 / S3 case; steps 2 and 3 are the sticky steps")))
    assert len({c["name"] for c in cases + twins}) == len(cases) + len(twins), "duplicate case names"
    nb = len(cases)
    cases = cases + twins
    lon0, lat0, z0, st0, rel0 = arrays(cases)
    L, A_, Z, St, Fr, recs = run3(lon0, lat0, z0, st0, rel0)
    names = [c["name"] for c in cases]
    rows = [c["row"] for c in cases]
    Cn = len(cases)

    # ------------------------------------------------------------------ self-checks
    cnt_row = {f"S{n}": rows.count(f"S{n}") for n in range(1, 11)}
    assert all(v >= 1 for v in cnt_row.values()), cnt_row
    for nm in "SNW":
        n_s2 = sum(1 for c in cases if c["row"] == "S2" and c["info"].get("edge") == nm)
        assert n_s2 >= 1, f"edge {nm} has no S2 case"
    n_s2_edge = {nm: sum(1 for c in cases if c["row"] == "S2" and c["info"].get("edge") == nm) for nm in "SNW"}
    n_s3 = cnt_row["S3"]
    assert n_s3 >= 1
    s5q = [q for q, c in enumerate(cases) if c["row"] == "S5"]
    assert len(s5q) >= 1 and all(Z[q, 3] == 0.0 for q in s5q)
    ringq = [q for q, c in enumerate(cases) if c["info"].get("cls") == "ring"]
    for q in ringq:
        assert all(L[q, n] == L[q, 0] and A_[q, n] == A_[q, 0] and Z[q, n] == Z[q, 0] for n in range(1, 4))
        assert all((St[q, n], Fr[q, n]) == (1, 0) for n in range(1, 4))
    pairs = {(int(a_), int(b_)) for a_, b_ in zip(St.ravel(), Fr.ravel())}
    assert pairs <= {(1, 0), (3, 1), (3, 2), (4, 0)}, pairs  # codes 52 / 61 have no KELP pair
    assert np.isfinite(L).all() and np.isfinite(A_).all() and np.isfinite(Z).all(), "NaN"
    # skipped (edge, depth) have no case
    for s in skipped:
        assert not any(c["info"].get("cls") == "edge" and c["info"]["edge"] == s["edge"] and c["info"]["z_m"] == s["z_m"] for c in cases)
    # designed cases that must stay ALIVE throughout
    for q, c in enumerate(cases):
        if c["row"] in ("S1", "S6", "S7", "S9") and c["info"].get("cls") != "inland":
            assert all((St[q, n], Fr[q, n]) == (1, 0) for n in range(1, 4)), (c["name"], St[q], Fr[q])
        if c["row"] == "S8" and c["name"].startswith("s8_wall"):
            assert all((St[q, n], Fr[q, n]) == (1, 0) for n in range(1, 4)), c["name"]
        if c["row"] == "S10":
            assert list(St[q]) == [4, 4, 4, 1] and L[q, 1] == L[q, 0] and L[q, 2] == L[q, 0] and L[q, 3] != L[q, 0], (c["name"], St[q])
        if c["row"] == "S4":
            tw = names.index(c["info"]["twin_of"])
            assert all(np.array_equal(x[q], x[tw]) for x in (L, A_, Z, St, Fr)), "S4 twin differs"
        if c["row"] in ("S2", "S3"):  # sticky: frozen after step 1
            assert all(L[q, n] == L[q, 0] and A_[q, n] == A_[q, 0] and Z[q, n] == Z[q, 0] for n in range(1, 4))
            assert all((St[q, n], Fr[q, n]) == (St[q, 1], Fr[q, 1]) for n in range(2, 4))
    inland_out = [(c["name"], list(St[q]), list(Fr[q])) for q, c in enumerate(cases) if c["info"].get("cls") == "inland"]
    # each (3, 2) case alone, and the batch, agree (knife edge)
    for q, c in enumerate(cases):
        if c["row"] == "S3" and "twin_of" not in c["info"]:
            L1, A1, Z1, St1, Fr1, _ = run3(lon0[q:q + 1], lat0[q:q + 1], z0[q:q + 1], st0[q:q + 1], rel0[q:q + 1])
            assert all(np.array_equal(x[0], y[q]) for x, y in ((L1, L), (A1, A_), (Z1, Z), (St1, St), (Fr1, Fr))), c["name"]
    checks["self_checks"] = dict(rows_have_case=cnt_row, n_S2_per_open_edge=n_s2_edge, n_S3=n_s3, n_S5=len(s5q),
                                 S5_all_end_z_0=True, S7_ring_unchanged_bitwise=len(ringq), codes_52_61_absent=True,
                                 pairs_seen=sorted(pairs), no_nan=True, replica_equals_rk4_step_sweep=True,
                                 S3_p2t2c_case_refound=True, skipped_edges_have_no_case=True, S4_twins_equal_originals=True,
                                 S3_cases_batch_equals_alone=True, S10_status_sequence="[4, 4, 4, 1] (frozen, ALIVE and moving in step 2)")
    checks["s7_inland_outcomes"] = inland_out

    # ------------------------------------------------------------------ payload per step, alpha per step
    for n, rec in enumerate(recs):
        assert rec["idx_vel"] == 0 and rec["idx_vel_next"] == 1, rec
        assert rec["lerp"] == (n > 0)
    alphas = [float(rec["alpha"]) if rec["alpha"] is not None else 0.0 for rec in recs]
    assert alphas[0] == 0.0 and all(abs(alphas[n] - n * DT / 86400.0) < 1e-12 for n in range(3)), alphas
    nn0 = find_nearest_nodes(mesh, lon0, lat0)
    e0, ind0 = find_containing_elements(mesh, lon0, lat0, nn0)
    elem0 = np.where(ind0, e0, -1).astype(np.int64)

    # ------------------------------------------------------------------ write
    info = dict(kelp_version=S.kelp.__version__, kelp_commit=C.KELP_COMMIT, contract="MERGE_SPEC v1.28 F-E (P2-T1e, D-057, D-058)",
                mesh_setup=dict(exact_nearest=S.exact_nearest, grid_hash_cell=S.grid_hash_cell, grid_hash_cell_rule=S.rule),
                step_call="rk4_step(state, vel, mesh, 1200.0, 1.0, uv_interp='nemo_cgrid', vel_next=..., dt_to_next=...), nearest_node -1; "
                          "activate_released(state, step_i) before each step",
                payload=[dict(step=n, **{k: v for k, v in rec.items()}) for n, rec in enumerate(recs)],
                alpha_per_step=alphas, j_star=r["j_star"], r007=dict(x=r["x"], y=r["y"], node_lat=r["node_lat"]),
                skipped_edges=skipped, s3_sweep=sweep_info, rng=f"numpy default_rng({SEED})",
                n_cases=Cn, case_counts_per_row=cnt_row,
                cases={c["name"]: dict(row=c["row"], **c["info"]) for c in cases},
                clarifications=[
                    "S3 margins: local plane x = (lon - lon_SW)*M*cos(lat of the point) (translation added; the literal lon*M*cos(...) gives errors of ~0.7 m at lon -101; literal values stored as margin_*_literal_m)",
                    "S4 row = twins of every S2 / S3 case (own row, same start; steps 2 and 3 are the sticky steps)",
                    "designed S2/S3/S8 edge particles: edge element = the one with the largest outward normal velocity at the depth "
                    "(probe at a = 0.5, 1e-4 inside; first maximum in KELP element order); n_edge_elements in skipped_edges = wet edge "
                    "elements whose column is deeper than the design depth",
                    "S8 wall particles: depth = mid-depth of the level with the largest eastward u in the column (at 10 m only one column has u > 0, 1.6e-7 m/s)",
                    "S7 inland points keep row S7 by design whatever their outcome (outcomes in checks)",
                    "S1/S6/S7/S9/S10/wall rows are by design; S1/S6/S7(ring)/S9/wall asserted (ALIVE, NONE) at every step",
                    "S1/S9/S10 positions drawn with default_rng(SEED) from interior wet T points (S1/S10: neighbourhood wet and deeper than 320 m)"])
    np.savez(f"{a.out_dir}/cases.npz",
             case=np.array(names, dtype="U32"), row=np.array(rows, dtype="U4"), release_step=rel0.astype(np.int64),
             lon=L, lat=A_, z=Z, status=St.astype(np.int32), failure_reason=Fr.astype(np.int8), elem0=elem0,
             t=np.array([0.0, 1200.0, 2400.0, 3600.0]),
             idx_vel=np.array([r_["idx_vel"] for r_ in recs], np.int64), idx_vel_next=np.array([r_["idx_vel_next"] for r_ in recs], np.int64),
             dt_to_next=np.array([r_["dt_to_next"] for r_ in recs], np.float64), info=json.dumps(info, default=jc))
    z_ = np.load(f"{a.out_dir}/cases.npz")
    exp = dict(case="U", row="U", release_step="i8", lon="f8", lat="f8", z="f8", status="i4", failure_reason="i1", elem0="i8", t="f8",
               idx_vel="i8", idx_vel_next="i8", dt_to_next="f8")
    for k_, d_ in exp.items():
        assert z_[k_].dtype.kind == np.dtype(d_).kind and (d_ == "U" or z_[k_].dtype == np.dtype(d_)), (k_, z_[k_].dtype)
    assert z_["lon"].shape == (Cn, 4) and z_["t"].shape == (4,) and z_["idx_vel"].shape == (3,)
    checks["dtypes_shapes"] = "pass"
    files = {"cases.npz": dict(bytes=os.path.getsize(f"{a.out_dir}/cases.npz"), sha256=C.sha(f"{a.out_dir}/cases.npz"))}
    cmd = "/home/danliba/parcels-gpu/orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_edge.py"
    inputs = C.input_list([C.GOLD_CFG, "/home/danliba/data/derived/p0/PROVENANCE.json"])
    prov = C.provenance(a.out_dir, "P2-T2d kelp_edge (F-E)", SELF, [COMMON], inputs, cmd, checks, files,
                        dict(info=info, seed=SEED, runtime_s=round(time.time() - t_start, 1),
                             functions_called=["kelp.core.config.load_config", "kelp.core.mesh.set_exact_nearest",
                                               "kelp.core.mesh.apply_grid_hash_cell_rule", "kelp.tracking._resolve_time_bracket",
                                               "kelp.tracking._build_vel_payload", "kelp.numerics.integrators.rk4_step",
                                               "kelp.numerics.integrators._make_stage_vels",
                                               "kelp.numerics.nemo_cgrid.interp_nemo_cgrid3d", "kelp.numerics.nemo_cgrid._level_coord",
                                               "kelp.core.mesh.find_nearest_nodes", "kelp.core.mesh.find_containing_elements",
                                               "kelp.core.release.build_release_state", "kelp.core.release.activate_released"]))
    pp = f"{a.out_dir}/PROVENANCE.json"
    prov["decisions"] = "D-052, D-053, D-054, D-055, D-057, D-058, D-059"
    prov["contract"] = "MERGE_SPEC v1.28 F-E as amended by P2-T1e"
    with open(pp, "w") as f:
        json.dump(prov, f, indent=1, default=jc)
    print(json.dumps(dict(counts=cnt_row, s2_per_edge=n_s2_edge, skipped=skipped, s3=s3_info, checks=checks["self_checks"]), indent=1, default=jc))
    print("written", a.out_dir, "n_cases", Cn, "time", round(time.time() - t_start, 1))


if __name__ == "__main__":
    main()
