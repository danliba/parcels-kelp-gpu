"""P6-O2 fixture F-T (STAGING, not golden): KELP's own T sampling (kelp.numerics.nemo_cgrid.sample_field_nemo_cgrid) at a designed point
set, on W10 T records 0 and 10 (votemper). MERGE_SPEC Phase 6 TS2 / TS4 / VG1, tolerances P6.G6.1 temperature_rule. Oracle env only,
stock KELP (PR #6, e72e3b76), the fork is never imported:

  orchestra/bin/run-oracle python /home/danli/parcels-gpu/oracle/p6/p6_fixture_temperature.py --out-dir ~/data/staging/p6/temperature

Mesh / dataset set-up: oracle/p2_common.setup() (as run_tracking sets it up for the p0 golden config; imported, not modified).
Point groups (all float64 lon, lat, z (m positive down)), seed 20131001, positions through the KELP element corners by the bilinear
rule of fixture_kelp_edge.py (pos()):
  interior, coast, partial_bottom (z in the last, partial cell; z = H; z = H - 1e-9), halo (elements of the first / last element row and
  column of the wet region of the mesh), on_edge (fractions 0, 1/4, 1/2, 3/4, 1 of an element side), node (the 4 corners), interface
  (z = zw[k] exactly), plus NOT-wet groups kept apart: dry (dry-ring element centres, nlev_e = 0), outside (beyond the mesh), below_floor
  (z > H in a wet column). The contract's "F-T holds only wet positions" is the flag `wet` = group in the first set.
Stored per point: group, lon, lat, z, KELP element index (find_containing_elements), ok, elem (j, i), nlev_e, H_e, k by KELP's rule
(clip(searchsorted(zw, z, side="right") - 1, 0, K - 1)), and the values of records 0 and 10 as float64 (KELP returns the float32 cell
value widened). Self-checks stop the script.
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
GROUPS = list(N) + list(N_NOTWET)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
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
    cor = np.asarray(mesh._nemo_cgrid_corners)
    zw = np.asarray(mesh._nemo_cgrid_zw)
    e3b = np.asarray(mesh._nemo_cgrid_e3b)
    K = len(zw) - 1
    clon = np.asarray(mesh.nodes_lon[cor], np.float64)
    clat = np.asarray(mesh.nodes_lat[cor], np.float64)
    ne = len(ej)
    wet_c = nlev > 0
    Hcol = np.zeros((ny, nx))
    jj, ii = np.nonzero(wet_c)
    Hcol[jj, ii] = zw[nlev[jj, ii] - 1] + e3b[jj * nx + ii]
    nlev_e = nlev[ej[:, 0], ej[:, 1]]
    H_e = Hcol[ej[:, 0], ej[:, 1]]
    wet_e = nlev_e > 0
    # neighbours (cells) for coast / interior
    pad = np.zeros((ny + 2, nx + 2), bool)
    pad[1:-1, 1:-1] = wet_c
    nb_wet = np.ones((ny, nx), bool)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            nb_wet &= pad[1 + dj:1 + dj + ny, 1 + di:1 + di + nx]
    coast_e = wet_e & ~nb_wet[ej[:, 0], ej[:, 1]]
    inter_e = wet_e & nb_wet[ej[:, 0], ej[:, 1]]
    # halo: elements on the first / last element row / column of the mesh (wet ones)
    jmin, jmax, imin, imax = ej[:, 0].min(), ej[:, 0].max(), ej[:, 1].min(), ej[:, 1].max()
    halo_e = wet_e & ((ej[:, 0] == jmin) | (ej[:, 0] == jmax) | (ej[:, 1] == imin) | (ej[:, 1] == imax))
    # also the wet elements that touch the first / last rows within 2 cells (near the halo)
    halo2_e = wet_e & ((ej[:, 0] <= jmin + 1) | (ej[:, 0] >= jmax - 1) | (ej[:, 1] <= imin + 1) | (ej[:, 1] >= imax - 1))

    def pos(e, u, v):
        L, A = clon[e], clat[e]
        lo = (1 - v) * ((1 - u) * L[:, 0] + u * L[:, 1]) + v * ((1 - u) * L[:, 3] + u * L[:, 2])
        la = (1 - v) * ((1 - u) * A[:, 0] + u * A[:, 1]) + v * ((1 - u) * A[:, 3] + u * A[:, 2])
        return lo, la

    cols = {k: [] for k in ("group", "lon", "lat", "z")}

    def add(g, lo, la, z):
        n = len(lo)
        cols["group"].append(np.full(n, GROUPS.index(g), np.int8))
        cols["lon"].append(lo); cols["lat"].append(la); cols["z"].append(z)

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
    z = zb + rng.uniform(0.0, 1.0, n) * (H_e[e] - zb)           # inside the last (partial) cell
    z[:third] = H_e[e][:third]                                  # z = H exactly
    z[third:2 * third] = (H_e[e] - 1e-9)[third:2 * third]
    add("partial_bottom", lo, la, z)
    n = N["halo"]; e = np.concatenate([pick(halo_e, n // 2), pick(halo2_e, n - n // 2)]); u, v = uni(n, 0.0, 1.0); lo, la = pos(e, u, v)
    add("halo", lo, la, rng.uniform(0.0, 1.0, n) * H_e[e])
    n = N["on_edge"]; e = pick(wet_e, n)
    fr = rng.choice(np.array([0.0, 0.25, 0.5, 0.75, 1.0]), n)
    side = rng.integers(0, 4, n)                                # 0: v=0, 1: v=1, 2: u=0, 3: u=1
    u = np.where(side == 2, 0.0, np.where(side == 3, 1.0, fr)); v = np.where(side == 0, 0.0, np.where(side == 1, 1.0, fr))
    lo, la = pos(e, u, v)
    add("on_edge", lo, la, rng.uniform(0.0, 1.0, n) * H_e[e])
    n = N["node"]; e = pick(wet_e, n); c = rng.integers(0, 4, n)
    add("node", clon[e, c].copy(), clat[e, c].copy(), rng.uniform(0.0, 1.0, n) * H_e[e])
    n = N["interface"]; e = pick(inter_e, n); u, v = uni(n); lo, la = pos(e, u, v)
    k = (rng.uniform(0.0, 1.0, n) * nlev_e[e]).astype(np.int64)         # 0 .. nlev_e - 1: the top of level k
    add("interface", lo, la, zw[k].copy())
    # not wet
    dry_e = ~wet_e
    n = N_NOTWET["dry"]; e = pick(dry_e, n); lo, la = pos(e, np.full(n, 0.5), np.full(n, 0.5))
    add("dry", lo, la, rng.uniform(0.0, 100.0, n))
    n = N_NOTWET["outside"]
    add("outside", np.full(n, clon.min() - 1.0) + rng.uniform(0, 0.5, n), clat.mean() + rng.uniform(-1, 1, n), rng.uniform(0.0, 100.0, n))
    n = N_NOTWET["below_floor"]; e = pick(wet_e & (H_e < zw[K] - 5.0), n); u, v = uni(n); lo, la = pos(e, u, v)
    add("below_floor", lo, la, H_e[e] + rng.uniform(0.5, 3.0, n))

    P = {k: np.concatenate(v) for k, v in cols.items()}
    lon, lat, z, grp = P["lon"], P["lat"], P["z"], P["group"]
    Np = len(lon)
    # ---- KELP: element, ok, value
    nn = find_nearest_nodes(mesh, lon, lat)
    e_k, ok = find_containing_elements(mesh, lon, lat, nn)
    e_k = np.asarray(e_k).astype(np.int64)
    ok = np.asarray(ok, bool)
    e_use = np.where(ok, e_k, 0)
    j_e, i_e = ej[e_use, 0], ej[e_use, 1]
    k_kelp = np.clip(np.searchsorted(zw, z, side="right") - 1, 0, K - 1)
    nl = nlev_e[e_use]
    He = H_e[e_use]
    t_file = f"{C.FORC}T.nc"
    ds = xr.open_dataset(t_file)
    times = ds["time_counter"].values
    vals = np.full((len(RECORDS), Np), np.nan)
    raw = {}
    for r, rec in enumerate(RECORDS):
        arr = np.asarray(ds[VAR].isel(time_counter=rec).values)
        assert arr.dtype == np.float32 and arr.shape == (K, ny, nx), (arr.dtype, arr.shape)
        flat = np.ascontiguousarray(arr.reshape(K, ny * nx))
        raw[rec] = flat
        vals[r] = sample_field_nemo_cgrid(flat, mesh, lon, lat, z)
    vals2 = np.stack([sample_field_nemo_cgrid(raw[rec], mesh, lon, lat, z) for rec in RECORDS])
    # ---- self-checks
    wetgrp = grp < len(N)
    ref = np.stack([raw[rec][k_kelp, j_e * nx + i_e].astype(np.float64) for rec in RECORDS])
    chk = {}
    chk["wet_points_found_in_wet_element_k_lt_nlev"] = dict(
        expected="ok, nlev_e > 0, k_kelp < nlev_e for every wet-group point", measured=dict(
            n_wet=int(wetgrp.sum()), n_not_ok=int((~ok & wetgrp).sum()), n_dry_elem=int((wetgrp & (nl == 0)).sum()),
            n_k_ge_nlev=int((wetgrp & (k_kelp >= nl)).sum())),
        PASS=bool((ok & (nl > 0) & (k_kelp < nl))[wetgrp].all()))
    chk["values_finite_where_wet"] = dict(expected="finite for every wet-group point, both records",
                                          measured=dict(n_nonfinite=int((~np.isfinite(vals[:, wetgrp])).sum())),
                                          PASS=bool(np.isfinite(vals[:, wetgrp]).all()))
    same = np.array_equal(vals[:, ok].view(np.uint64), ref[:, ok].view(np.uint64)) if False else bool(
        (vals[:, ok].view(np.uint64) == ref[:, ok].view(np.uint64)).all())
    chk["kelp_equals_independent_index_expression"] = dict(
        expected="KELP value == float64(rec[k, j_e, i_e]) bitwise, ok points (NaN == NaN by bits)",
        measured=dict(n_differ=int((vals[:, ok].view(np.uint64) != ref[:, ok].view(np.uint64)).sum())), PASS=same)
    chk["rerun_bitwise"] = dict(expected="second call bit-identical", measured=dict(n_differ=int((vals.view(np.uint64) != vals2.view(np.uint64)).sum())),
                                PASS=bool((vals.view(np.uint64) == vals2.view(np.uint64)).all()))
    chk["wet_k_rule_equals_contract_clip_nlev"] = dict(
        expected="clip(searchsorted-1, 0, K-1) == clip(..., 0, nlev_e-1) at every wet point (TS2's form)",
        measured=dict(n_differ=int((wetgrp & (k_kelp != np.clip(np.searchsorted(zw, z, side='right') - 1, 0, nl - 1))).sum())),
        PASS=bool(not (wetgrp & (k_kelp != np.clip(np.searchsorted(zw, z, side='right') - 1, 0, nl - 1))).any()))
    # land handling as KELP does it (recorded)
    land = {}
    for gname in list(N_NOTWET):
        m_ = grp == GROUPS.index(gname)
        land[gname] = dict(n=int(m_.sum()), n_ok=int(ok[m_].sum()), n_nan_rec0=int(np.isnan(vals[0, m_]).sum()),
                           n_nan_rec10=int(np.isnan(vals[1, m_]).sum()),
                           n_finite=int(np.isfinite(vals[:, m_]).sum()))
    chk["land_handling_recorded"] = dict(
        expected="dry / outside points: NaN (KELP: NaN outside every cell or for a dry-ring cell); below_floor recorded",
        measured=land, PASS=bool(land["dry"]["n_nan_rec0"] == land["dry"]["n"] and land["outside"]["n_nan_rec0"] == land["outside"]["n"]
                                 and land["outside"]["n_ok"] == 0))
    # group stats
    gstat = {}
    for gi, gname in enumerate(GROUPS):
        m_ = grp == gi
        gstat[gname] = dict(n=int(m_.sum()), n_ok=int(ok[m_].sum()), n_finite_rec0=int(np.isfinite(vals[0, m_]).sum()),
                            n_distinct_elements=int(len(np.unique(e_k[m_ & ok]))), k_min=int(k_kelp[m_].min()), k_max=int(k_kelp[m_].max()),
                            n_k_eq_nlev_minus_1=int((k_kelp[m_] == nl[m_] - 1).sum()), n_z_eq_zw=int(np.isin(z[m_], zw).sum()),
                            n_z_eq_H=int((z[m_] == He[m_]).sum()))
    # element-edge / node points: how many sit within rounding of an element edge (info)
    out = dict(group=grp, group_names=np.array(GROUPS), wet=wetgrp, lon=lon, lat=lat, z=z, record=np.array(RECORDS, np.int64),
               kelp_elem=np.where(ok, e_k, -1), kelp_ok=ok, elem_j=np.where(ok, j_e, -1), elem_i=np.where(ok, i_e, -1),
               nlev_e=np.where(ok, nl, -1), H_e=np.where(ok, He, np.nan), k_kelp=k_kelp, value=vals, zw=zw)
    path = f"{a.out_dir}/temperature_f_t.npz"
    np.savez(path, **out)
    failed = [k for k, v in chk.items() if not v["PASS"]]
    prov = dict(task="P6-O2 F-T (staging, NOT golden, NOT frozen)", contract="MERGE_SPEC Phase 6 DRAFT r2 TS2 / TS4 / VG1; tolerances P6.G6.1 temperature_rule",
                created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                code="KELP (CliDyn/kelp PR #6) commit e72e3b76f5463d13eb1ee9081c89236b6356ac91, kelp-tracker %s, oracle env, unmodified; function kelp.numerics.nemo_cgrid.sample_field_nemo_cgrid" % kelp.__version__,
                command="orchestra/bin/run-oracle python /home/danli/parcels-gpu/oracle/p6/p6_fixture_temperature.py --out-dir " + a.out_dir,
                scripts=[dict(path=os.path.abspath(__file__), sha256=sha(os.path.abspath(__file__))),
                         dict(path="/home/danli/parcels-gpu/oracle/p2_common.py", sha256=sha("/home/danli/parcels-gpu/oracle/p2_common.py"))],
                inputs=[dict(path=t_file, sha256=sha(t_file), variable=VAR, records=list(RECORDS), time_counter=[str(times[r]) for r in RECORDS]),
                        dict(path=C.MESH, sha256=sha(C.MESH)), dict(path=C.GOLD_CFG, sha256=sha(C.GOLD_CFG))],
                seed=SEED, n_points=int(Np), n_wet=int(wetgrp.sum()), groups=gstat, self_checks=chk,
                files=[dict(path=path, bytes=os.path.getsize(path), sha256=sha(path))],
                open_points=["TS2 clips k to nlev_e-1, KELP clips to K-1: identical at all wet points here (check wet_k_rule...), differ only for z > H (group below_floor, value NaN in KELP when k >= nlev_e)",
                             "the contract fixes no point counts per group; 10^4 wet points in total were designed here (G6.1 says 10^4)",
                             "T file is the W10 crop (grid_T.nc, 11 records, 50 levels, 390x373), the Peru crop of the October 2013 T file; records 0 and 10 = 2013-10-01 and 2013-10-11 12:00"],
                env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, kelp=kelp.__version__),
                wall_s=round(time.time() - t_start, 1), peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1))
    with open(f"{a.out_dir}/PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    print(json.dumps({k: v["PASS"] for k, v in chk.items()}), "wall", prov["wall_s"], "rss", prov["peak_rss_mb"])
    if failed:
        print("SELF-CHECK FAILED", failed, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
