"""P6-O3 / P6-O3b fixture F-T, rebuilt (STAGING, not golden, not frozen): MERGE_SPEC v1.96 + P6-T1f VG1a, TS2 / TS4 / KD1-KD5 (D-273 M4,
water-only temperature). KELP's own T sampling (kelp.numerics.nemo_cgrid.sample_field_nemo_cgrid, stock KELP PR #6, e72e3b76, oracle env,
the fork is never imported) at a designed point set on W10 T records 0 and 10 (votemper). Run:

  orchestra/bin/run-oracle python /home/danli/parcels-gpu/oracle/p6/p6_fixture_temperature_r2.py --out-dir ~/data/staging/p6/temperature_r2

Derived from oracle/p6/p6_fixture_temperature.py (P6-O2, unchanged); differences: edge / node depth rule, per-point class by the
element KELP finds, t_kelp and t_contract, the group coastal_bottom with its release table, the eight VG1a self-checks.
t_contract is an independent expression (never the fork): float64(rec[min(k_kelp, nlev_e - 1), j_e, i_e]) at nlev_e >= 1, else the NaN
constant 0x7FF8000000000000 (no read). The T array is the xarray-decoded record (land = NaN), the read_tsw-style array.
Build 3 (P6-O3b) changes vs build 2: (1) self-check 6 follows the P6-T1f wording; (2) cb_edge points exactly on the shared edge (S9 rule).
"""
import argparse
import hashlib
import json
import os
import platform
import sys
import time

import numpy as np

sys.path.insert(0, "/home/danli/parcels-gpu/oracle")
import p2_common as C  # noqa: E402

SEED = 20131001
RECORDS = (0, 10)
VAR = "votemper"
N = dict(interior=3500, coast=1500, partial_bottom=1500, halo=1000, on_edge=1000, node=500, interface=1000)
N_NOTWET = dict(dry=60, outside=20, below_floor=40)
GROUPS = list(N) + list(N_NOTWET) + ["coastal_bottom"]
CB = dict(cb_floor_full=300, cb_thick=300, cb_thick_deep=300, cb_H=300, cb_iface=300, cb_edge=600, cb_node=600, cb_rule4=280, cb_dry_adjacent=200)
SUBGROUPS = list(N) + list(N_NOTWET) + list(CB)
CLASSES = ["W", "KD1", "KD2", "KD3", "KD4", "KD5", "O"]
NANBITS = np.uint64(0x7FF8000000000000)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def bits(a):
    return np.ascontiguousarray(a, dtype=np.float64).view(np.uint64)


def contract_value(rec3, k_kelp, nle, j_e, i_e, found):
    """TS2 / TS4 independent expression: float64(rec[min(k, nlev_e - 1), j_e, i_e]) if found and nlev_e >= 1, else the NaN constant.
    Reads only water cells; no cell is read for a point without water cell."""
    out = np.full(len(k_kelp), np.nan)
    out[:] = np.array([NANBITS]).view(np.float64)[0]
    m = found & (nle >= 1)
    kk = np.minimum(k_kelp[m], nle[m] - 1)
    out[m] = rec3[kk, j_e[m], i_e[m]].astype(np.float64)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    out_dir = os.path.expanduser(a.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    t_start = time.time()
    import resource
    import xarray as xr
    import kelp
    from kelp.core.mesh import find_containing_elements, find_nearest_nodes
    from kelp.numerics.nemo_cgrid import sample_field_nemo_cgrid

    S = C.setup()
    mesh, ny, nx = S.mesh, S.ny, S.nx
    rng = np.random.default_rng(SEED)
    nlev = np.asarray(mesh._nemo_cgrid_nlev_raster).astype(np.int64)
    ej = np.asarray(mesh._nemo_cgrid_elem_ji).astype(np.int64)
    cor = np.asarray(mesh._nemo_cgrid_corners).astype(np.int64)
    zw = np.asarray(mesh._nemo_cgrid_zw)
    e3b = np.asarray(mesh._nemo_cgrid_e3b)
    K = len(zw) - 1
    e3t_1d = np.diff(zw)
    clon = np.asarray(mesh.nodes_lon[cor], np.float64)
    clat = np.asarray(mesh.nodes_lat[cor], np.float64)
    ne = len(ej)
    nnode = int(cor.max()) + 1
    wet_c = nlev > 0
    Hcol = np.zeros((ny, nx))
    jj, ii = np.nonzero(wet_c)
    Hcol[jj, ii] = zw[nlev[jj, ii] - 1] + e3b[jj * nx + ii]
    nlev_e = nlev[ej[:, 0], ej[:, 1]]
    H_e = Hcol[ej[:, 0], ej[:, 1]]
    wet_e = nlev_e > 0
    zwn_e = np.where(wet_e & (nlev_e < K), zw[np.minimum(nlev_e, K)], np.nan)     # zw[nlev_e]; NaN if nlev_e = K or dry
    pad = np.zeros((ny + 2, nx + 2), bool)
    pad[1:-1, 1:-1] = wet_c
    nb_wet = np.ones((ny, nx), bool)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            nb_wet &= pad[1 + dj:1 + dj + ny, 1 + di:1 + di + nx]
    coast_e = wet_e & ~nb_wet[ej[:, 0], ej[:, 1]]
    inter_e = wet_e & nb_wet[ej[:, 0], ej[:, 1]]
    jmin, jmax, imin, imax = ej[:, 0].min(), ej[:, 0].max(), ej[:, 1].min(), ej[:, 1].max()
    halo_e = wet_e & ((ej[:, 0] == jmin) | (ej[:, 0] == jmax) | (ej[:, 1] == imin) | (ej[:, 1] == imax))
    halo2_e = wet_e & ((ej[:, 0] <= jmin + 1) | (ej[:, 0] >= jmax - 1) | (ej[:, 1] <= imin + 1) | (ej[:, 1] >= imax - 1))

    # ---- T records (read_tsw-style: decoded, land NaN) and the rule-4 cells R (derived land, finite raw T, element cells)
    t_file = f"{C.FORC}T.nc"
    ds = xr.open_dataset(t_file)
    times = ds["time_counter"].values
    fillv = float(ds[VAR].encoding.get("_FillValue"))
    rec3 = {}
    for rec in RECORDS:
        arr = np.asarray(ds[VAR].isel(time_counter=rec).values)
        assert arr.dtype == np.float32 and arr.shape == (K, ny, nx), (arr.dtype, arr.shape)
        rec3[rec] = arr
    elemcell = np.zeros((ny, nx), bool)
    elemcell[1:, 1:] = True
    Rcell = (nlev == 0) & elemcell & np.isfinite(rec3[RECORDS[0]][0]) & np.isfinite(rec3[RECORDS[1]][0])
    R_e = Rcell[ej[:, 0], ej[:, 1]]
    land3 = np.arange(K)[:, None, None] >= nlev[None]                  # every land cell (k >= nlev, nlev = 0 columns, R)

    # ---- topology: nodes, edges (sides of the bilinear corner order c0 c1 / c3 c2 / c0 c3 / c1 c2)
    SIDE = np.array([[0, 1], [3, 2], [0, 3], [1, 2]])                    # side s: (c at fraction 0, c at fraction 1)
    side_a, side_b = cor[:, SIDE[:, 0]], cor[:, SIDE[:, 1]]               # (ne, 4)
    ekey = np.minimum(side_a, side_b) * nnode + np.maximum(side_a, side_b)
    uk, inv = np.unique(ekey.ravel(), return_inverse=True)
    inv = inv.reshape(ne, 4)
    e_wet = np.zeros(len(uk), np.int64); e_dry = np.zeros(len(uk), np.int64)
    e_minH = np.full(len(uk), np.inf); e_minzw = np.full(len(uk), np.inf)
    ww = np.repeat(wet_e, 4); Hh = np.repeat(np.where(wet_e, H_e, np.inf), 4)
    zz = np.repeat(np.where(wet_e & (nlev_e < K), zw[np.minimum(nlev_e, K)], np.inf), 4)
    np.add.at(e_wet, inv.ravel(), ww.astype(np.int64)); np.add.at(e_dry, inv.ravel(), (~ww).astype(np.int64))
    np.minimum.at(e_minH, inv.ravel(), Hh); np.minimum.at(e_minzw, inv.ravel(), zz)
    n_wet_nd = np.zeros(nnode, np.int64); n_dry_nd = np.zeros(nnode, np.int64)
    nd_minH = np.full(nnode, np.inf); nd_minzw = np.full(nnode, np.inf)
    np.add.at(n_wet_nd, cor.ravel(), np.repeat(wet_e, 4).astype(np.int64)); np.add.at(n_dry_nd, cor.ravel(), np.repeat(~wet_e, 4).astype(np.int64))
    np.minimum.at(nd_minH, cor.ravel(), np.repeat(np.where(wet_e, H_e, np.inf), 4))
    np.minimum.at(nd_minzw, cor.ravel(), np.repeat(np.where(wet_e & (nlev_e < K), zw[np.minimum(nlev_e, K)], np.inf), 4))
    nd_dry = n_dry_nd > 0

    def pos(e, u, v):
        L, A = clon[e], clat[e]
        lo = (1 - v) * ((1 - u) * L[:, 0] + u * L[:, 1]) + v * ((1 - u) * L[:, 3] + u * L[:, 2])
        la = (1 - v) * ((1 - u) * A[:, 0] + u * A[:, 1]) + v * ((1 - u) * A[:, 3] + u * A[:, 2])
        return lo, la

    def side_uv(side, fr):
        u = np.where(side == 2, 0.0, np.where(side == 3, 1.0, fr)); v = np.where(side == 0, 0.0, np.where(side == 1, 1.0, fr))
        return u, v

    cols = {k: [] for k in ("group", "sub", "lon", "lat", "z", "lim_floor", "lim_zw")}

    def add(g, lo, la, z, sub=None, lim_floor=None, lim_zw=None):
        n = len(lo)
        cols["group"].append(np.full(n, GROUPS.index(g), np.int8))
        cols["sub"].append(np.full(n, SUBGROUPS.index(sub or g), np.int8) if not isinstance(sub, np.ndarray) else sub.astype(np.int8))
        cols["lon"].append(lo); cols["lat"].append(la); cols["z"].append(z)
        cols["lim_floor"].append(np.full(n, np.nan) if lim_floor is None else lim_floor)
        cols["lim_zw"].append(np.full(n, np.nan) if lim_zw is None else lim_zw)

    def pick(mask, n):
        idx = np.nonzero(mask)[0]
        return idx[rng.integers(0, len(idx), n)]

    def uni(n, lo=0.03, hi=0.97):
        return rng.uniform(lo, hi, n), rng.uniform(lo, hi, n)

    n = N["interior"]; e = pick(inter_e, n); u, v = uni(n); lo, la = pos(e, u, v)
    add("interior", lo, la, rng.uniform(0.0, 1.0, n) * H_e[e])
    n = N["coast"]; e = pick(coast_e, n); u, v = uni(n, 0.01, 0.99); lo, la = pos(e, u, v)
    add("coast", lo, la, rng.uniform(0.0, 1.0, n) * H_e[e])
    n = N["partial_bottom"]; e = pick(wet_e, n); u, v = uni(n); lo, la = pos(e, u, v)
    zb = zw[nlev_e[e] - 1]
    third = n // 3
    z = zb + rng.uniform(0.0, 1.0, n) * (H_e[e] - zb)
    z[:third] = H_e[e][:third]
    z[third:2 * third] = (H_e[e] - 1e-9)[third:2 * third]
    add("partial_bottom", lo, la, z)
    n = N["halo"]; e = np.concatenate([pick(halo_e, n // 2), pick(halo2_e, n - n // 2)]); u, v = uni(n, 0.0, 1.0); lo, la = pos(e, u, v)
    add("halo", lo, la, rng.uniform(0.0, 1.0, n) * H_e[e])

    # on_edge (rule: z <= shallowest floor and z < min zw[nlev] of the elements sharing the edge / node; all sharing elements wet)
    n = N["on_edge"]; m = 4 * n
    e = pick(wet_e, m); fr = rng.choice(np.array([0.0, 0.25, 0.5, 0.75, 1.0]), m); side = rng.integers(0, 4, m)
    ua = rng.uniform(0.0, 1.0, m)
    isnode = (fr == 0.0) | (fr == 1.0)
    nd = np.where(fr == 0.0, side_a[e, side], side_b[e, side])
    ei = inv[e, side]
    allwet = np.where(isnode, n_dry_nd[nd] == 0, e_dry[ei] == 0)
    lf = np.where(isnode, nd_minH[nd], e_minH[ei]); lz = np.where(isnode, nd_minzw[nd], e_minzw[ei])
    sel = np.nonzero(allwet)[0][:n]
    assert len(sel) == n
    e, fr, side, ua, lf, lz = e[sel], fr[sel], side[sel], ua[sel], lf[sel], lz[sel]
    u, v = side_uv(side, fr); lo, la = pos(e, u, v)
    lim = np.minimum(lf, lz)
    add("on_edge", lo, la, ua * lim, lim_floor=lf, lim_zw=lz)               # ua in [0, 1): z < min(zw[nlev]) and z < floor
    n_edge_rejected = int(m - allwet.sum())
    n = N["node"]; m = 4 * n
    e = pick(wet_e, m); c = rng.integers(0, 4, m); ua = rng.uniform(0.0, 1.0, m)
    nd = cor[e, c]
    allwet = n_dry_nd[nd] == 0
    sel = np.nonzero(allwet)[0][:n]
    assert len(sel) == n
    e, c, ua, nd = e[sel], c[sel], ua[sel], nd[sel]
    lim = np.minimum(nd_minH[nd], nd_minzw[nd])
    add("node", clon[e, c].copy(), clat[e, c].copy(), ua * lim, lim_floor=nd_minH[nd], lim_zw=nd_minzw[nd])
    n_node_rejected = int(m - allwet.sum())

    n = N["interface"]; e = pick(inter_e, n); u, v = uni(n); lo, la = pos(e, u, v)
    k = (rng.uniform(0.0, 1.0, n) * nlev_e[e]).astype(np.int64)
    add("interface", lo, la, zw[k].copy())
    dry_e = ~wet_e
    n = N_NOTWET["dry"]; e = pick(dry_e, n); lo, la = pos(e, np.full(n, 0.5), np.full(n, 0.5))
    add("dry", lo, la, rng.uniform(0.0, 100.0, n))
    n = N_NOTWET["outside"]
    add("outside", np.full(n, clon.min() - 1.0) + rng.uniform(0, 0.5, n), clat.mean() + rng.uniform(-1, 1, n), rng.uniform(0.0, 100.0, n))
    n = N_NOTWET["below_floor"]; e = pick(wet_e & (H_e < zw[K] - 5.0), n); u, v = uni(n); lo, la = pos(e, u, v)
    add("below_floor", lo, la, H_e[e] + rng.uniform(0.5, 3.0, n))

    # ---- NEW group coastal_bottom
    coastal_e = wet_e & nd_dry[cor].any(axis=1)
    full_e = wet_e & (nlev_e < K) & (H_e == zwn_e)                         # full bottom cell (thickness == reference thickness)
    thick_e = wet_e & (nlev_e < K) & (H_e > zwn_e)                         # thickened bottom cell (e3b > e3t_1d[nlev - 1])
    part_e = wet_e & (H_e < np.where(np.isnan(zwn_e), np.inf, zwn_e))      # partial bottom cell (H_e < zw[nlev_e])
    cb_pool = dict(coastal=int(coastal_e.sum()), full=int((coastal_e & full_e).sum()), thick=int((coastal_e & thick_e).sum()),
                   partial=int((coastal_e & part_e).sum()))
    n = CB["cb_floor_full"]; e = pick(coastal_e & full_e, n); u, v = uni(n); lo, la = pos(e, u, v)
    add("coastal_bottom", lo, la, zwn_e[e].copy(), sub="cb_floor_full")
    def thick_pts(mask, n, sub):
        e = pick(mask, n); u, v = uni(n); lo, la = pos(e, u, v)
        t3 = n // 3
        z = zwn_e[e] + rng.uniform(0.0, 1.0, n) * (H_e[e] - zwn_e[e])
        z[:t3] = zwn_e[e][:t3]; z[t3:2 * t3] = H_e[e][t3:2 * t3]
        add("coastal_bottom", lo, la, z, sub=sub)

    if (coastal_e & thick_e).any():
        thick_pts(coastal_e & thick_e, CB["cb_thick"], "cb_thick")
    # The mesh has NO coastal element with a thickened bottom cell (all 1209 thickened cells are nlev = 49, deep ocean): cb_thick is
    # empty (reported as a shortfall). cb_thick_deep is an EXTRA, clearly labelled sub-group of thickened elements anywhere, so that the
    # KD2 case is still exercised; it is not counted for the coastal_bottom class minimums.
    thick_pts(thick_e, CB["cb_thick_deep"], "cb_thick_deep")
    n = CB["cb_H"]; e = pick(coastal_e & part_e, n); u, v = uni(n); lo, la = pos(e, u, v)
    add("coastal_bottom", lo, la, H_e[e].copy(), sub="cb_H")
    n = CB["cb_iface"]; e = pick(coastal_e, n); u, v = uni(n); lo, la = pos(e, u, v)
    add("coastal_bottom", lo, la, zw[nlev_e[e] - 1].copy(), sub="cb_iface")
    # cb_edge (build 3, P6-O3b): points EXACTLY on the shared edge, as oracle/fixture_kelp_edge.py S9 (l. 360-385): one coordinate is
    # bitwise the node value (the edge is a meridian or a parallel), the other is the midpoint (a + b) / 2 of the two node values.
    # Element sides of a wet element whose edge is shared with a dry element; only sides whose two nodes share a coordinate bitwise.
    ar = np.arange(ne)[:, None]
    elo_a, elo_b = clon[ar, SIDE[:, 0][None, :]], clon[ar, SIDE[:, 1][None, :]]
    ela_a, ela_b = clat[ar, SIDE[:, 0][None, :]], clat[ar, SIDE[:, 1][None, :]]
    vert_s = elo_a == elo_b                                                      # meridian: lon bitwise constant
    horz_s = (ela_a == ela_b) & ~vert_s                                          # parallel: lat bitwise constant
    shared_dry_s = wet_e[:, None] & (e_dry[inv] > 0)
    cand_s = shared_dry_s & (vert_s | horz_s)
    cb_edge_info = dict(n_wet_dry_sides=int(shared_dry_s.sum()), n_axis_aligned=int(cand_s.sum()), n_meridian=int((shared_dry_s & vert_s).sum()),
                        n_parallel=int((shared_dry_s & horz_s).sum()), n_rejected_not_axis_aligned=int((shared_dry_s & ~cand_s).sum()))
    es_wet = np.nonzero(cand_s.ravel())[0]
    n = CB["cb_edge"]; q = es_wet[rng.integers(0, len(es_wet), n)]
    e, side = q // 4, q % 4
    _unused_fr = rng.uniform(0.05, 0.95, n)      # draw kept so later groups use the same random stream as build 2; the point is the midpoint
    a_lo, b_lo, a_la, b_la = elo_a[e, side], elo_b[e, side], ela_a[e, side], ela_b[e, side]
    vs = vert_s[e, side]
    lo = np.where(vs, a_lo, (a_lo + b_lo) / 2.0)
    la = np.where(vs, (a_la + b_la) / 2.0, a_la)
    cb_edge_seg = dict(e=e, side=side, a_lo=a_lo, b_lo=b_lo, a_la=a_la, b_la=b_la, vs=vs)
    shal = np.minimum(nd_minH[side_a[e, side]], nd_minH[side_b[e, side]])        # shallowest floor of the wet elements around the edge's nodes
    kind = np.arange(n) % 4
    z = np.select([kind == 0, kind == 1, kind == 2], [np.zeros(n), H_e[e] / 2, shal], H_e[e])
    add("coastal_bottom", lo, la, z, sub="cb_edge")
    n = CB["cb_node"]
    cand = np.argwhere(wet_e[:, None] & nd_dry[cor])                              # (element, corner) of coastal wet elements touching dry
    q = cand[rng.integers(0, len(cand), n)]
    e, c = q[:, 0], q[:, 1]
    kind = np.arange(n) % 4
    z = np.select([kind == 0, kind == 1, kind == 2], [np.zeros(n), H_e[e] / 2, nd_minH[cor[e, c]]], H_e[e])
    add("coastal_bottom", clon[e, c].copy(), clat[e, c].copy(), z, sub="cb_node")
    # cb_rule4: elements of the rule-4 cells R: interior points and edge points, z in [0, 100)
    r4 = np.nonzero(R_e)[0]
    n = CB["cb_rule4"]; half = n // 2
    e = np.concatenate([r4[np.arange(half) % len(r4)], r4[np.arange(n - half) % len(r4)]])
    u, v = uni(half); fr = rng.uniform(0.0, 1.0, n - half); side = rng.integers(0, 4, n - half); u2, v2 = side_uv(side, fr)
    lo, la = pos(e, np.concatenate([u, u2]), np.concatenate([v, v2]))
    add("coastal_bottom", lo, la, rng.uniform(0.0, 100.0, n), sub="cb_rule4")

    # cb_dry_adjacent: EXTRA sub-group (not in VG1a): interior points of dry elements that share a node with a wet element, the dry side
    # of the coast. Edge / node points of wet coastal elements are almost never found in the (few) dry elements, so KD4 >= 100 needs it.
    dry_adj = (~wet_e) & (n_wet_nd[cor] > 0).any(axis=1)
    n = CB["cb_dry_adjacent"]; e = pick(dry_adj, n); u, v = uni(n); lo, la = pos(e, u, v)
    add("coastal_bottom", lo, la, rng.uniform(0.0, 100.0, n), sub="cb_dry_adjacent")
    cb_pool["dry_adjacent_elements"] = int(dry_adj.sum())

    P = {k: np.concatenate(v) for k, v in cols.items()}
    lon, lat, z, grp, sub = P["lon"], P["lat"], P["z"], P["group"], P["sub"]
    Np = len(lon)
    # ---- KELP: element, ok, value
    nn = find_nearest_nodes(mesh, lon, lat)
    e_k, ok = find_containing_elements(mesh, lon, lat, nn)
    e_k = np.asarray(e_k).astype(np.int64)
    ok = np.asarray(ok, bool)
    e_use = np.where(ok, e_k, 0)
    j_e, i_e = ej[e_use, 0], ej[e_use, 1]
    k_kelp = np.clip(np.searchsorted(zw, z, side="right") - 1, 0, K - 1)
    nl = np.where(ok, nlev_e[e_use], -1)
    He = np.where(ok, H_e[e_use], np.nan)
    zwn = np.where(ok, zwn_e[e_use], np.nan)
    t_kelp = np.full((len(RECORDS), Np), np.nan)
    raw = {}
    for r, rec in enumerate(RECORDS):
        flat = np.ascontiguousarray(rec3[rec].reshape(K, ny * nx))
        raw[rec] = flat
        t_kelp[r] = sample_field_nemo_cgrid(flat, mesh, lon, lat, z)
    t_kelp2 = np.stack([sample_field_nemo_cgrid(raw[rec], mesh, lon, lat, z) for rec in RECORDS])

    # ---- class by the element KELP finds
    cls = np.full(Np, CLASSES.index("O"), np.int8)
    wf = ok & (nl >= 1)
    below_zw = wf & (z >= np.where(nl < K, zwn, np.inf)) & (nl < K)         # z >= zw[nlev_e]  (nlev_e < K)
    Wm = wf & ~below_zw
    cls[Wm] = CLASSES.index("W")
    cls[below_zw & (z > He)] = CLASSES.index("KD3")
    cls[below_zw & (z <= He) & (He == zwn)] = CLASSES.index("KD1")
    cls[below_zw & (z <= He) & (He > zwn)] = CLASSES.index("KD2")
    dryf = ok & (nl == 0)
    cls[dryf & ~R_e[e_use]] = CLASSES.index("KD4")
    cls[dryf & R_e[e_use]] = CLASSES.index("KD5")
    below_H = Wm & (z > He) & (nl < K) & (z < np.where(np.isnan(zwn), np.inf, zwn))

    t_contract = np.stack([contract_value(rec3[rec], k_kelp, nl, j_e, i_e, ok) for rec in RECORDS])

    # ---- self-checks
    chk = {}
    cn = np.array(CLASSES)[cls]
    gn = np.array(GROUPS)[grp]
    sn = np.array(SUBGROUPS)[sub]
    counts = {}
    for s_ in SUBGROUPS:
        ms = sn == s_
        counts[s_] = {c_: int((ms & (cn == c_)).sum()) for c_ in CLASSES if (ms & (cn == c_)).any()}
    designed = np.isin(gn, ["interior", "coast", "halo", "on_edge", "node", "interface"])
    badcls = designed & np.isin(cn, ["KD3", "KD4", "KD5", "O"])
    chk["class_recorded"] = dict(
        expected="exactly one class per point; no interior / coast / halo / on_edge / node / interface point in KD3, KD4, KD5 or O",
        measured=dict(n_points=int(Np), n_classified=int(((cls >= 0) & (cls < len(CLASSES))).sum()), n_designed_in_KD3_KD4_KD5_O=int(badcls.sum()),
                      counts_per_subgroup_class=counts), PASS=bool((cls >= 0).all() and not badcls.any()))
    kel_ref = np.stack([raw[rec][k_kelp, j_e * nx + i_e].astype(np.float64) for rec in RECORDS])
    nd1 = int((bits(t_kelp[:, ok]) != bits(kel_ref[:, ok])).sum())
    chk["kelp_equals_independent_index_expression"] = dict(
        expected="t_kelp == float64(rec[k_kelp, j_e, i_e]) bitwise at every found point (NaN by bits)", measured=dict(n_differ=nd1), PASS=nd1 == 0)
    ind = np.stack([rec3[rec][np.minimum(k_kelp, np.maximum(nl - 1, 0)), j_e, i_e].astype(np.float64) for rec in RECORDS])
    bW = bits(t_contract) == bits(t_kelp)
    cW = bool(bW[:, cls == CLASSES.index("W")].all())
    m13 = np.isin(cn, ["KD1", "KD2", "KD3"])
    c13 = bool((bits(t_contract)[:, m13] == bits(ind)[:, m13]).all())
    m45 = np.isin(cn, ["KD4", "KD5", "O"])
    c45 = bool((bits(t_contract)[:, m45] == NANBITS).all())
    chk["contract_value_rule"] = dict(
        expected="t_contract == t_kelp bitwise at W; == float64(rec[nlev_e - 1, j_e, i_e]) at KD1-KD3; == 0x7FF8000000000000 at KD4, KD5, O",
        measured=dict(n_W_differ=int((~bW[:, cls == CLASSES.index("W")]).sum()), n_KD123_differ=int((bits(t_contract)[:, m13] != bits(ind)[:, m13]).sum()),
                      n_KD45O_not_nan_constant=int((bits(t_contract)[:, m45] != NANBITS).sum())), PASS=cW and c13 and c45)
    nfin = int((~np.isfinite(t_contract[:, wf])).sum())
    chk["water_values_finite"] = dict(expected="t_contract finite at every point with nlev_e >= 1, both records",
                                      measured=dict(n_points_nlev_ge_1=int(wf.sum()), n_nonfinite=nfin), PASS=nfin == 0)
    nlv = {}
    okall = True
    for name, val in (("nan", np.nan), ("+inf", np.inf), ("_FillValue", fillv), ("999.0", 999.0)):
        d = 0
        for r, rec in enumerate(RECORDS):
            c3 = rec3[rec].copy()
            c3[land3] = np.float32(val)
            tc = contract_value(c3, k_kelp, nl, j_e, i_e, ok)
            d += int((bits(tc) != bits(t_contract[r])).sum())
        nlv[name] = d
        okall &= d == 0
    chk["no_land_value"] = dict(expected="t_contract recomputed with every land cell (k >= nlev, nlev = 0 columns, R) set to NaN, +inf, _FillValue (%r), 999.0 is bitwise unchanged" % fillv,
                                measured=dict(n_differ_per_replacement=nlv, n_land_cells=int(land3.sum()), n_R_cells=int(Rcell.sum())), PASS=bool(okall))
    differ = ~bW
    nd_cls = {c_: int(differ[:, cn == c_].sum()) for c_ in CLASSES}
    kn = np.isnan(t_kelp); cnn = np.isnan(t_contract)
    k13 = bool((kn[:, m13].all()) and np.isfinite(t_contract[:, m13]).all())
    k5 = cn == "KD5"
    # VG1a check (6), P6-T1f wording: KD5 KELP == the raw value at (k_KELP, j_e, i_e) bitwise (finite or NaN), contract the NaN constant
    kd5_ok = bool((bits(t_kelp[:, k5]) == bits(kel_ref[:, k5])).all() and (bits(t_contract[:, k5]) == NANBITS).all())
    kd4_ok = bool((kn[:, cn == "KD4"]).all() and cnn[:, cn == "KD4"].all())
    o_ok = bool(kn[:, cn == "O"].all() and cnn[:, cn == "O"].all())
    only = all(nd_cls[c_] == 0 for c_ in ("W", "KD4", "O"))
    dm = gn == "dry"
    dry_exc = dm & (cn == "KD5")
    # dry group: KELP NaN, except finite where the raw value is finite in R (at those points KELP == the raw value bitwise)
    dry_ok = bool(np.isnan(t_kelp[:, dm & ~dry_exc]).all() and (bits(t_kelp[:, dry_exc]) == bits(kel_ref[:, dry_exc])).all())
    chk["kelp_differences_recorded"] = dict(
        expected="t_contract != t_kelp (by bits) only at KD1-KD3 (KELP NaN, contract finite) and KD5 (KELP == raw value at (k_KELP, j_e, i_e), finite or NaN; contract the NaN constant); KD4 and O both NaN; dry group: KELP NaN except finite where the raw value is finite in R",
        measured=dict(n_differ_values_per_class=nd_cls, counts_per_class={c_: int((cn == c_).sum()) for c_ in CLASSES},
                      kd123_kelp_nan_contract_finite=k13, kd5_kelp_equals_raw_contract_nan_constant=kd5_ok, kd4_both_nan=kd4_ok, o_both_nan=o_ok,
                      dry_group_kelp_nan_except_raw_finite_in_R=dry_ok, n_dry_in_KD5=int(dry_exc.sum()),
                      kd5_kelp_finite_rec0=int(np.isfinite(t_kelp[0, k5]).sum()), kd5_kelp_nan_rec0=int(np.isnan(t_kelp[0, k5]).sum())),
        PASS=bool(only and k13 and kd5_ok and kd4_ok and o_ok and dry_ok))
    de = np.isin(gn, ["on_edge", "node"])
    okd = (z[de] <= P["lim_floor"][de]) & (z[de] < P["lim_zw"][de])
    okd2 = (z[de] <= He[de]) & (nl[de] >= 1) & (k_kelp[de] < nl[de])
    # cb_edge exactly on its segment by the S9 construction: constant coordinate bitwise equal at both nodes and at the point,
    # the other coordinate bitwise (a + b) / 2 and inside [min, max] of the two node values; node values re-read from the mesh nodes
    cs = cb_edge_seg
    cbe = sn == "cb_edge"
    assert int(cbe.sum()) == len(cs["e"])
    plo, pla = lon[cbe], lat[cbe]
    vs_ = cs["vs"]
    ia, ib = side_a[cs["e"], cs["side"]], side_b[cs["e"], cs["side"]]
    node_ok = (np.asarray(mesh.nodes_lon[ia], np.float64) == cs["a_lo"]) & (np.asarray(mesh.nodes_lon[ib], np.float64) == cs["b_lo"]) & \
        (np.asarray(mesh.nodes_lat[ia], np.float64) == cs["a_la"]) & (np.asarray(mesh.nodes_lat[ib], np.float64) == cs["b_la"])
    const_ok = np.where(vs_, (cs["a_lo"] == cs["b_lo"]) & (plo == cs["a_lo"]), (cs["a_la"] == cs["b_la"]) & (pla == cs["a_la"]))
    mid_ok = np.where(vs_, pla == (cs["a_la"] + cs["b_la"]) / 2.0, plo == (cs["a_lo"] + cs["b_lo"]) / 2.0)
    in_seg = np.where(vs_, (pla >= np.minimum(cs["a_la"], cs["b_la"])) & (pla <= np.maximum(cs["a_la"], cs["b_la"])),
                      (plo >= np.minimum(cs["a_lo"], cs["b_lo"])) & (plo <= np.maximum(cs["a_lo"], cs["b_lo"])))
    shared_ok = (e_dry[inv[cs["e"], cs["side"]]] > 0) & wet_e[cs["e"]]
    on_seg = node_ok & const_ok & mid_ok & in_seg & shared_ok
    chk["edge_node_depth_rule"] = dict(
        expected="every designed on_edge / node point: z <= shallowest floor and z < min zw[nlev] of the elements sharing the edge / node (all wet); the found element then has k_kelp < nlev_e; every cb_edge point lies exactly on its shared (wet / dry) edge segment by the S9 construction (constant coordinate bitwise the node value, other = (a + b) / 2, inside the segment)",
        measured=dict(n_points=int(de.sum()), n_rule_violated=int((~okd).sum()), n_found_not_W=int((~okd2).sum()),
                      n_candidates_rejected_touching_dry=dict(on_edge=n_edge_rejected, node=n_node_rejected),
                      cb_edge=dict(n_points=int(cbe.sum()), n_not_on_segment=int((~on_seg).sum()), n_node_coords_mismatch=int((~node_ok).sum()),
                                   n_constant_coord_not_bitwise=int((~const_ok).sum()), n_other_coord_not_midpoint=int((~mid_ok).sum()),
                                   n_outside_segment=int((~in_seg).sum()), n_edge_not_wet_dry_shared=int((~shared_ok).sum()), **cb_edge_info)),
        PASS=bool(okd.all() and okd2.all() and on_seg.all()))
    rr = bool((bits(t_kelp) == bits(t_kelp2)).all())
    chk["rerun_bitwise"] = dict(expected="second KELP call bit-identical", measured=dict(n_differ=int((bits(t_kelp) != bits(t_kelp2)).sum())), PASS=rr)

    # class minimums in coastal_bottom
    cbm = gn == "coastal_bottom"
    cbm_true = cbm & (sn != "cb_thick_deep") & (sn != "cb_dry_adjacent")        # without both extra sub-groups
    cbm_nothick = cbm & (sn != "cb_thick_deep")
    cbc_core = {c_: int((cbm_true & (cn == c_)).sum()) for c_ in CLASSES}
    cbc = {c_: int((cbm_nothick & (cn == c_)).sum()) for c_ in CLASSES}         # VG1a minimums reading: KD2 over cb_thick_deep, KD4 with cb_dry_adjacent
    cbc_all = {c_: int((cbm & (cn == c_)).sum()) for c_ in CLASSES}
    cb_thick_deep_kd2 = int(((sn == "cb_thick_deep") & (cn == "KD2")).sum())
    mins = dict(KD1=100, KD2=100, KD4=100, KD5=1, W=500)
    cbc_vg = dict(cbc); cbc_vg["KD2"] = cb_thick_deep_kd2                       # KD2 counted over cb_thick_deep (P6-T1f)
    shortfalls = {c_: dict(required=v_, got=cbc_vg[c_]) for c_, v_ in mins.items() if cbc_vg[c_] < v_}
    if cbm.sum() < 2000:
        shortfalls["coastal_bottom_total"] = dict(required=2000, got=int(cbm.sum()))
    shortfalls["coastal_KD2_in_coastal_elements_without_cb_thick_deep"] = dict(required=100, got=cbc_core["KD2"], note="no coastal element has a thickened bottom cell in this mesh (P6-T1f fixture fact)")

    gstat = {}
    for gi_, gname in enumerate(GROUPS):
        m_ = grp == gi_
        gstat[gname] = dict(n=int(m_.sum()), n_ok=int(ok[m_].sum()), n_finite_t_contract_rec0=int(np.isfinite(t_contract[0, m_]).sum()),
                            n_finite_t_kelp_rec0=int(np.isfinite(t_kelp[0, m_]).sum()), n_distinct_elements=int(len(np.unique(e_k[m_ & ok]))),
                            n_z_eq_zw=int(np.isin(z[m_], zw).sum()), n_z_eq_H=int((z[m_] == He[m_]).sum()),
                            classes={c_: int((cn[m_] == c_).sum()) for c_ in CLASSES}, n_below_H_flag=int(below_H[m_].sum()))
    out = dict(group=grp, group_names=np.array(GROUPS), subgroup=sub, subgroup_names=np.array(SUBGROUPS), wet=grp < len(N),
               lon=lon, lat=lat, z=z, record=np.array(RECORDS, np.int64), kelp_elem=np.where(ok, e_k, -1), kelp_ok=ok,
               elem_j=np.where(ok, j_e, -1), elem_i=np.where(ok, i_e, -1), nlev_e=nl, H_e=He, zw_nlev_e=zwn, k_kelp=k_kelp,
               cls=cls, class_names=np.array(CLASSES), below_H=below_H, t_kelp=t_kelp, t_contract=t_contract, zw=zw,
               design_lim_floor=P["lim_floor"], design_lim_zw=P["lim_zw"])
    path = f"{out_dir}/temperature_f_t.npz"
    np.savez(path, **out)
    rel = np.nonzero(cbm)[0]
    relpath = f"{out_dir}/coastal_bottom_release.npz"
    np.savez(relpath, lon=lon[rel], lat=lat[rel], z=z[rel], release_time=np.zeros(len(rel)), cls=cn[rel], subgroup=sn[rel],
             record=np.zeros(len(rel), np.int64), t_kelp=t_kelp[:, rel], t_contract=t_contract[:, rel], records=np.array(RECORDS, np.int64))
    failed = [k for k, v in chk.items() if not v["PASS"]]
    prov = dict(task="P6-O3b F-T third build (staging, NOT golden, NOT frozen)", status=("ALL 8 SELF-CHECKS PASS" if not failed else "SELF-CHECK FAILED: %s (fixture files written for diagnosis only, not usable)" % failed),
                contract="MERGE_SPEC Phase 6 v1.96 + P6-T1f (D-275, uncommitted in the main checkout): TS2 / TS4 / KD1-KD5, VG1a incl. check (6) and 'Fixture facts from the build'; tolerances P6.G6.1 temperature_rule (i)/(ii), temperature_no_land_value, P6.G6.2 no_land_value_run",
                created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                code="KELP (CliDyn/kelp PR #6) commit e72e3b76f5463d13eb1ee9081c89236b6356ac91, kelp-tracker %s, oracle env, unmodified; function kelp.numerics.nemo_cgrid.sample_field_nemo_cgrid" % kelp.__version__,
                command="orchestra/bin/run-oracle python /home/danli/parcels-gpu/oracle/p6/p6_fixture_temperature_r2.py --out-dir " + out_dir,
                scripts=[dict(path=os.path.abspath(__file__), sha256=sha(os.path.abspath(__file__))),
                         dict(path="/home/danli/parcels-gpu/oracle/p2_common.py", sha256=sha("/home/danli/parcels-gpu/oracle/p2_common.py"))],
                inputs=[dict(path=t_file, sha256=sha(t_file), variable=VAR, records=list(RECORDS), time_counter=[str(times[r]) for r in RECORDS], fill_value=fillv),
                        dict(path=C.MESH, sha256=sha(C.MESH)), dict(path=C.GOLD_CFG, sha256=sha(C.GOLD_CFG))],
                seed=SEED, n_points=int(Np), n_wet_designed=int((grp < len(N)).sum()), groups=gstat,
                class_counts={c_: int((cn == c_).sum()) for c_ in CLASSES}, counts_per_subgroup_class=counts,
                coastal_bottom_class_counts_without_both_extra_subgroups=cbc_core,
                coastal_bottom_class_counts_with_cb_dry_adjacent_without_cb_thick_deep=cbc,
                coastal_bottom_class_counts_all=cbc_all, coastal_bottom_minimums=mins,
                coastal_bottom_class_counts_VG1a_reading=cbc_vg, shortfalls=shortfalls, coastal_pools=cb_pool,
                rule4_cells=[[int(j), int(i)] for j, i in np.argwhere(Rcell)], self_checks=chk,
                files=[dict(path=path, bytes=os.path.getsize(path), sha256=sha(path)), dict(path=relpath, bytes=os.path.getsize(relpath), sha256=sha(relpath))],
                release_table="coastal_bottom_release.npz: arrays lon, lat, z (float64, m positive down), release_time (all 0.0 s), cls (class name), subgroup, record (0: nominal record index into `records`), t_kelp / t_contract (2, n) for records 0 and 10; points of the group coastal_bottom in fixture order (includes the extra sub-groups cb_thick_deep and cb_dry_adjacent, identified by `subgroup`).",
                differences_from_builds_1_2=[
                    "build 3: self-check 6 kelp_differences_recorded follows the P6-T1f VG1a wording (KD5: KELP == raw value at (k_KELP, j_e, i_e) bitwise, finite or NaN, contract NaN constant; dry group: KELP NaN except at R points where KELP == raw)",
                    "build 3: cb_edge points exactly on the shared wet / dry edge as oracle/fixture_kelp_edge.py S9 (constant coordinate bitwise a node value, other = (a + b) / 2); only axis-aligned sides; check inside edge_node_depth_rule; random draw for the old fraction is kept so later groups use the same stream"],
                differences_from_P6_O2=[
                    "contract v1.96 (TS2 / TS4 water-only, KD1-KD5, VG1a) replaces draft r2 / VG1",
                    "on_edge / node designed points: only edges / nodes whose sharing elements are all wet; z < min(shallowest floor, min zw[nlev]) of them (the P6-O2 7 KD3 points cannot recur)",
                    "per point: class by the element KELP finds, below_H flag, zw[nlev_e], t_kelp, t_contract (independent expression), subgroup",
                    "new group coastal_bottom (sub-groups incl. the extras cb_thick_deep, cb_dry_adjacent) and its release table",
                    "four stale self-checks replaced by the eight VG1a self-checks; open_points[0] replaced by the KD counts",
                    "output folder temperature_r2 (temperature/ untouched)"],
                choices_where_vg1a_is_silent=[
                    "rule-4 cells R = nlev == 0, element cell (j >= 1, i >= 1), finite surface votemper in both records 0 and 10",
                    "cb_edge / cb_node third depth 'shallowest floor of the two elements' = min H over the WET elements around the edge's nodes / the node (a dry element has no floor)",
                    "cb_edge: midpoint of axis-aligned shared sides (S9 rule); depth rule unchanged",
                    "KD1 vs KD2 by exact equality H_e == zw[nlev_e] (measured: no nonzero |H - zw| < 1e-9 in the mesh)",
                    "cb_rule4 half interior points, half edge points of the 7 R elements, z uniform in [0, 100)"],
                env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, kelp=kelp.__version__),
                wall_s=round(time.time() - t_start, 1), peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1))
    with open(f"{out_dir}/PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    md = [f"# F-T r2, build 3 (P6-O3b) provenance (STAGING, not golden, not frozen)", "",
          f"- Status: {prov['status']}", f"- Created (UTC): {prov['created_utc']}", f"- Command: `{prov['command']}`",
          f"- Code: {prov['code']}", f"- Contract: {prov['contract']}", f"- Seed: {SEED}; records {list(RECORDS)} of `{t_file}` (variable {VAR})",
          f"- Points: {Np}; class counts {prov['class_counts']}", f"- Run: {prov['wall_s']} s wall, {prov['peak_rss_mb']} MB peak RSS, CPU only", "",
          "## Inputs (sha256)"] + [f"- {i['path']}: {i['sha256']}" for i in prov["inputs"]] + ["", "## Scripts (sha256)"] + \
         [f"- {s['path']}: {s['sha256']}" for s in prov["scripts"]] + ["", "## Output files"] + \
         [f"- {f_['path']}: {f_['bytes']} B, {f_['sha256']}" for f_ in prov["files"]] + \
         [f"- PROVENANCE.json (sha256 not self-listed; see conductor report)", "", "## coastal_bottom class counts",
          f"- without cb_thick_deep and cb_dry_adjacent: {cbc_core}", f"- with cb_dry_adjacent, without cb_thick_deep: {cbc}",
          f"- all: {cbc_all}", f"- VG1a minimums reading (KD2 over cb_thick_deep={cb_thick_deep_kd2}): {cbc_vg}", f"- shortfalls: {shortfalls}", "",
          "## Self-checks"] + [f"- {k}: {'PASS' if v['PASS'] else 'FAIL'}" for k, v in chk.items()] + ["", "## Differences from builds 1-2"] + \
         [f"- {d}" for d in prov["differences_from_builds_1_2"]] + ["", "## Differences from P6-O2"] + [f"- {d}" for d in prov["differences_from_P6_O2"]] + \
         ["", "## Release table", prov["release_table"], "", "## Choices where VG1a is silent"] + [f"- {d}" for d in prov["choices_where_vg1a_is_silent"]]
    with open(f"{out_dir}/PROVENANCE.md", "w") as f:
        f.write("\n".join(md) + "\n")
    print(json.dumps({k: v["PASS"] for k, v in chk.items()}), "wall", prov["wall_s"], "rss", prov["peak_rss_mb"])
    print("classes", prov["class_counts"], "cb", cbc, "shortfalls", shortfalls)
    if failed:
        print("SELF-CHECK FAILED", failed, file=sys.stderr)
        for k in failed:
            print(k, json.dumps(chk[k]["measured"], default=str)[:1500], file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
