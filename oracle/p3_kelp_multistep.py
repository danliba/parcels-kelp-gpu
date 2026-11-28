"""P3 fixture F-M kelp_multistep (MERGE_SPEC v1.43, v1.40 SC3; interpretations D-076 (3)). Oracle env, unmodified KELP.

    orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/p3_kelp_multistep.py

Builds the delayed-release release set (rng default_rng(20131101), draw order day, group, particle), runs KELP's run_tracking twice
(oracle/golden_kelp.py's config, n_steps 720, output_freq 12), writes codes.npz and PROVENANCE.json. A failed self-check raises: the
output directory is then moved to /home/danliba/oracle-scratch/p3_kelp_multistep_failed_<n>/ and nothing is placed in golden.

Design choices (test-data details, D-076 (3)):
 - an (edge, depth) without a candidate element is skipped by drawing the depth only among depths that have candidates, so P = 2000;
   skips are recorded in info["skipped"] (per day, edge, depth).
 - "interior" = wet element with H > 350 m whose 24-cell neighbourhood (49 x 49 block) is wet and inside the raster.
 - edge candidates: wet elements in the two rows / columns next to the edge with z < H; outward normal velocity at record d from KELP's
   own rk4_step at the element's probe point (a = 0.5, 1e-4 inside the open edge, as F-E), at time 86400 d, vn > 0.
 - per particle the draws are: (edge groups) depth, element (with replacement), a, b; (other groups) element (without replacement
   within the day and group), a, b. a, b = rng.uniform(0.05, 0.95).
 - position in the element: bilinear of the corner lon / lat (SW, SE, NE, NW) at (a, b), as F-E (pos()).
 - coast: wet element with at least one dry (nlev == 0) 8-neighbour inside the raster rows 1.., cols 1.. (the frame row / column 0 is
   not counted as land); bottom: e3t_0[nlev - 1] < e3t_1d[nlev - 1], z = H - 1; surface: z = 0.5; excluded everywhere: F-E S5's set
   (rule-4 rows R-1..R+1 in the last two columns).
"""
import contextlib
import io
import json
import os
import shutil
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p2_common as P2  # noqa: E402  (KELP setup / payload / step helpers; imports KELP, never the fork)
import p3_common as C  # noqa: E402

SELF = os.path.abspath(__file__)
HERE = os.path.dirname(SELF)
OUT = f"{C.P3}/kelp_multistep"
SCR = "/home/danliba/oracle-scratch/p3_kelp_multistep"
SEED = 20131101
DT = 1200.0
NSTEP = 720
EPS = 1e-4
GROUPS = ["edge_S", "edge_N", "edge_W", "coast", "bottom", "surface", "interior"]
NPER = dict(edge_S=40, edge_N=40, edge_W=40, coast=100, bottom=80, surface=60, interior=40)
DEPTHS = [10.0, 100.0, 300.0]
DAYS = range(5)


def erode(mask, r):
    ny, nx = mask.shape
    out = mask.copy()
    pad = np.zeros((ny + 2 * r, nx + 2 * r), bool)
    pad[r:r + ny, r:r + nx] = mask
    for dj in range(-r, r + 1):
        for di in range(-r, r + 1):
            out &= pad[r + dj:r + dj + ny, r + di:r + di + nx]
    return out


def build():
    import xarray as xr
    import yaml
    import kelp
    from kelp.core.config import load_config
    from kelp.tracking import run_tracking
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(SCR, exist_ok=True)
    t_all = time.time()
    S = P2.setup()
    mesh, ny, nx = S.mesh, S.ny, S.nx
    assert (ny, nx) == (390, 373)
    nlev = np.asarray(mesh._nemo_cgrid_nlev_raster)
    ej = np.asarray(mesh._nemo_cgrid_elem_ji).astype(np.int64)
    cor = np.asarray(mesh._nemo_cgrid_corners)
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
    md = xr.open_dataset(P2.MESH)
    e3t_0, e3t_1d = md["e3t_0"].values, md["e3t_1d"].values
    md.close()
    prov0 = json.load(open("/home/danliba/data/derived/p0/PROVENANCE.json"))
    sl = prov0["slices"]["peru"]
    R = sorted(int(r["j0"] - sl["ys"]) for r in prov0["crop_rule4_landed"])
    excl = np.zeros((ny, nx), bool)
    for jr in R:
        for j in (jr - 1, jr, jr + 1):
            if 0 <= j < ny:
                excl[j, nx - 2:] = True
    ok = wet & ~excl

    def pos(e, a, b):
        L, A = clon[e], clat[e]
        lo = (1 - b) * ((1 - a) * L[:, 0] + a * L[:, 1]) + b * ((1 - a) * L[:, 3] + a * L[:, 2])
        la = (1 - b) * ((1 - a) * A[:, 0] + a * A[:, 1]) + b * ((1 - a) * A[:, 3] + a * A[:, 2])
        return lo, la

    # ---- candidate sets
    edge_el = {"S": [(j, i) for j in (1, 2) for i in range(nx) if ok[j, i]],
               "N": [(j, i) for j in (ny - 2, ny - 1) for i in range(nx) if ok[j, i]],
               "W": [(j, i) for i in (1, 2) for j in range(ny) if ok[j, i]]}
    pad = np.zeros((ny + 2, nx + 2), bool)
    pad[1:-1, 1:-1] = True
    dry_nb = np.zeros((ny, nx), bool)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            if dj == 0 and di == 0:
                continue
            for j in range(1, ny):
                for i in range(1, nx):
                    jn, i_n = j + dj, i + di
                    if 1 <= jn < ny and 1 <= i_n < nx and nlev[jn, i_n] == 0 and wet[j, i]:
                        dry_nb[j, i] = True
    cand = dict(coast=np.argwhere(ok & dry_nb))
    kb = np.clip(nlev - 1, 0, None)
    jg, ig = np.indices(nlev.shape)
    partial = wet & (e3t_0[kb, jg, ig] < e3t_1d[kb])
    assert (Hcol[partial] > 1.0).all()
    cand["bottom"] = np.argwhere(ok & partial)
    cand["surface"] = np.argwhere(ok)
    cand["interior"] = np.argwhere(ok & erode(wet, 24) & (Hcol > 350.0))
    cand_counts = {k: int(len(v)) for k, v in cand.items()}
    assert all(v >= 100 for v in cand_counts.values()), cand_counts

    rng = np.random.default_rng(SEED)
    lon, lat, z, trel, day, group, ids_j, ids_i = [], [], [], [], [], [], [], []
    skipped, edge_cand_info = [], {}
    cache = P2.new_cache(S)
    for d in DAYS:
        vel, vnext, dtn, rec = P2.payload(S, cache, 86400.0 * d)
        assert rec["idx_a"] == d, rec
        # edge candidates at each depth: outward normal velocity at record d
        ec = {}
        for nm in "SNW":
            el = np.array(edge_el[nm], np.int64)
            for zd in DEPTHS:
                sel = el[Hcol[el[:, 0], el[:, 1]] > zd]
                e = eidx[sel[:, 0], sel[:, 1]]
                a_ = np.full(e.shape, 0.5)
                if nm == "S":
                    u_, v_ = a_, np.full(e.shape, EPS)
                elif nm == "N":
                    u_, v_ = a_, np.full(e.shape, 1 - EPS)
                else:
                    u_, v_ = np.full(e.shape, EPS), a_
                lo, la = pos(e, u_, v_)
                o = P2.step(S, P2.make_state(lo, la, np.full(e.shape, zd)), vel, vnext, dtn)
                vn = {"S": -np.asarray(o.v), "N": np.asarray(o.v), "W": -np.asarray(o.u)}[nm]
                out = sel[vn > 0]
                ec[(nm, zd)] = out
                edge_cand_info[f"d{d}_{nm}_{int(zd)}"] = dict(n_tested=int(len(sel)), n_outward=int(len(out)))
                if len(out) == 0:
                    skipped.append(dict(day=d, edge=nm, z_m=zd, n_tested=int(len(sel)), n_outflow=0))
        for g in GROUPS:
            n = NPER[g]
            if g.startswith("edge_"):
                nm = g[-1]
                have = [zd for zd in DEPTHS if len(ec[(nm, zd)]) > 0]
                assert have, (d, g)
                jl, il, zl = [], [], []
                for _ in range(n):
                    zd = float(have[rng.integers(len(have))])
                    c = ec[(nm, zd)]
                    q = c[rng.integers(len(c))]
                    jl.append(q[0]); il.append(q[1]); zl.append(zd)
                jl, il, zl = np.array(jl), np.array(il), np.array(zl)
                ab = rng.uniform(0.05, 0.95, size=(n, 2))
            else:
                c = cand[g]
                pick = rng.choice(len(c), n, replace=False)
                jl, il = c[pick, 0], c[pick, 1]
                ab = rng.uniform(0.05, 0.95, size=(n, 2))
                if g == "coast":
                    zl = np.full(n, 5.0)
                elif g == "bottom":
                    zl = Hcol[jl, il] - 1.0
                elif g == "surface":
                    zl = np.full(n, 0.5)
                else:
                    zl = np.full(n, 300.0)
            lo, la = pos(eidx[jl, il], ab[:, 0], ab[:, 1])
            lon += lo.tolist(); lat += la.tolist(); z += zl.tolist()
            trel += [86400.0 * d] * n; day += [d] * n; group += [g] * n
            ids_j += jl.tolist(); ids_i += il.tolist()
    lon, lat, z, trel = (np.array(x, np.float64) for x in (lon, lat, z, trel))
    day = np.array(day, np.int64)
    group = np.array(group, "U9")
    NP = lon.size
    assert NP == 2000, NP
    with open(f"{OUT}/release_set.txt", "w") as f:
        f.write("# F-M kelp_multistep release set (MERGE_SPEC v1.43, D-076 (3)): lon lat z(m, positive down) release_offset_s; "
                f"rule: default_rng({SEED}), per day 0..4 (offset 86400 d) groups {GROUPS} with {[NPER[g] for g in GROUPS]} particles; "
                "row order = particle_id\n")
        for a, b, c, t in zip(lon, lat, z, trel):
            f.write(f"{a:.17g} {b:.17g} {c:.17g} {t:.17g}\n")
    rl = np.loadtxt(f"{OUT}/release_set.txt", comments="#")
    assert np.array_equal(rl[:, 0], lon) and np.array_equal(rl[:, 1], lat) and np.array_equal(rl[:, 2], z) and np.array_equal(rl[:, 3], trel)
    np.savez(f"{OUT}/release_set.npz", lon=lon, lat=lat, z=z, t_release=trel, day=day, group=group)

    # ---- KELP runs
    cfg = {
        "mode": {"Fdrift2D": False, "Fdrift3D": True, "time_dir": 1.0, "track_failure_reason": True},
        "numerics": {"dt": DT, "integrator": "rk4", "uv_interp": "nemo_cgrid", "temporal_interp": True, "output_freq": 12},
        "mesh": {"type": "nemo", "nemo_grid": "cgrid", "meshpath": P2.MESH},
        "data": {"ncinput": f"{P2.FORC}T.nc", "inicloud": f"{OUT}/release_set.txt", "output_path": f"{OUT}/kelp_traj.nc",
                 "time_averaging": "instant"},
        "time": {"start_time_idx": 0, "n_steps": NSTEP, "on_exhausted": "stop"},
    }
    cfgp = f"{OUT}/kelp_config.yaml"
    open(cfgp, "w").write(yaml.safe_dump(cfg, sort_keys=False))
    walls = []
    outs = []
    for k, path in enumerate((f"{OUT}/kelp_traj.nc", f"{SCR}/kelp_traj_run2.nc")):
        cfg2 = json.loads(json.dumps(cfg))
        cfg2["data"]["output_path"] = path
        p = cfgp if k == 0 else f"{SCR}/kelp_config_run2.yaml"
        if k:
            open(p, "w").write(yaml.safe_dump(cfg2, sort_keys=False))
        if os.path.exists(path):
            os.remove(path)
        t0 = time.time()
        with contextlib.redirect_stdout(io.StringIO()):
            run_tracking(load_config(p), verbose=False)
        walls.append(time.time() - t0)
        d_ = xr.open_dataset(path)
        outs.append({v: d_[v].values for v in ("lon", "lat", "z", "status", "failure_reason", "time")})
        d_.close()
    r1, r2 = outs
    checks = {}
    t = ((r1["time"] - np.datetime64("2013-10-01T12:00:00", "ns")) / np.timedelta64(1, "s")).astype(np.float64)
    assert np.array_equal(t, np.arange(1, 61) * 14400.0), t[:3]
    assert r1["lon"].shape == (NP, 60), r1["lon"].shape
    live = r1["status"] != 4  # D-077: KELP writes NaN lon, lat, z for NOT_RELEASED rows (status 4)
    checks["c3_finite"] = bool(all(np.isfinite(r1[k][live]).all() for k in ("lon", "lat", "z")))
    checks["c3_nonfinite_only_at_status4"] = bool(all(((~np.isfinite(r1[k])) <= (~live)).all() for k in ("lon", "lat", "z")))

    def bits(a):
        return np.ascontiguousarray(a).view(np.uint8)  # bit pattern, NaN included

    checks["c4_second_run_bit_identical"] = bool(all(r1[k].shape == r2[k].shape and r1[k].dtype == r2[k].dtype
                                                      and np.array_equal(bits(r1[k]), bits(r2[k]))
                                                      for k in ("lon", "lat", "z", "status", "failure_reason")))
    checks["wall_s_runs"] = walls
    T = np.arange(61) * 14400.0
    st = np.concatenate([np.full((NP, 1), 4), r1["status"]], axis=1).astype(np.int8)
    fr = np.concatenate([np.zeros((NP, 1)), r1["failure_reason"]], axis=1).astype(np.int8)
    LON = np.concatenate([lon[:, None], r1["lon"]], axis=1)
    LAT = np.concatenate([lat[:, None], r1["lat"]], axis=1)
    Z = np.concatenate([z[:, None], r1["z"]], axis=1)
    counts = np.zeros((61, 5, 5), np.int64)
    for s in range(5):
        for r in range(5):
            counts[:, s, r] = ((st == s) & (fr == r)).sum(axis=0)
    assert counts.sum(axis=(1, 2)).tolist() == [NP] * 61, "status or reason code outside 0..4"
    pairs = {(int(a), int(b)) for a, b in zip(st.ravel(), fr.ravel())}
    checks["c5_pairs"] = dict(found=sorted(pairs), ok=bool(pairs <= {(1, 0), (3, 1), (3, 2), (4, 0), (2, 0)}))
    n4 = [(int((st[:, k] == 4).sum()), int((trel >= T[k]).sum())) for k in range(61)]
    checks["c2_not_released_counts"] = dict(ok=all(a == b for a, b in n4), first_mismatch=next(((k, n4[k]) for k in range(61) if n4[k][0] != n4[k][1]), None))
    # transitions ALIVE (1) -> OUTSIDE (3) between consecutive records
    trans = (st[:, :-1] == 1) & (st[:, 1:] == 3)
    first = trans.any(axis=1)
    kk = np.where(first, trans.argmax(axis=1) + 1, -1)
    n32 = (first & (fr[np.arange(NP), np.clip(kk, 0, 60)] == 2))
    per = {}
    for d in DAYS:
        per[str(d)] = {g: int((first & (day == d) & (group == g)).sum()) for g in GROUPS}
    per_32 = {g: int((n32 & (group == g)).sum()) for g in GROUPS}
    grp_tot = {g: int((first & (group == g)).sum()) for g in GROUPS}
    days_with = sorted({int(d) for d in day[first]})
    n_other_to3 = int(((st == 3).any(axis=1) & ~first).sum())
    c1 = dict(n_alive_to_outside=int(first.sum()), days_with_transition=days_with, by_group=grp_tot, by_day_group=per,
              n_32=int(n32.sum()), n_32_by_group=per_32, n_outside_without_prior_alive_record=n_other_to3)
    c1["ok"] = bool(first.sum() >= 50 and len(days_with) >= 3 and all(grp_tot[g] >= 1 for g in ("edge_S", "edge_N", "edge_W", "coast")))
    checks["c1_transitions"] = c1
    inter = group == "interior"
    exp_int = np.where(T[None, :] <= trel[:, None], 4, 1)
    checks["c6_interior_stays_alive_1_0"] = dict(n=int(inter.sum()), ok=bool((st[inter] == exp_int[inter]).all() and (fr[inter] == 0).all()))
    info = dict(seed=SEED, per_day_group_transitions=per, transitions_by_group=grp_tot, n_32=int(n32.sum()), n_32_by_group=per_32,
                skipped=skipped, candidate_counts=cand_counts, edge_candidates=edge_cand_info, rule4_rows_R=R,
                group_counts={g: int((group == g).sum()) for g in GROUPS})
    np.savez(f"{OUT}/codes.npz", t=T, status=st, failure_reason=fr, lon=LON, lat=LAT, z=Z, counts=counts, info=json.dumps(info))
    ok_all = (checks["c3_finite"] and checks["c4_second_run_bit_identical"] and checks["c5_pairs"]["ok"]
              and checks["c2_not_released_counts"]["ok"] and c1["ok"] and checks["c6_interior_stays_alive_1_0"]["ok"])
    if not ok_all:
        n = 1
        while os.path.exists(f"{SCR}_failed_{n}"):
            n += 1
        json.dump(dict(checks=checks, info=info), open(f"{SCR}/checks_failed.json", "w"), indent=1, default=str)
        shutil.move(OUT, f"{SCR}_failed_{n}")
        print(json.dumps(dict(checks=checks), indent=1, default=str))
        raise SystemExit(f"F-M self-check FAILED; outputs moved to {SCR}_failed_{n}; nothing in golden")
    files = {f: C.file_entry(f"{OUT}/{f}") for f in sorted(os.listdir(OUT)) if f != "PROVENANCE.json"}
    inputs = [dict(path=p, sha256=C.sha(p)) for p in (P2.MESH, f"{P2.FORC}T.nc", f"{P2.FORC}U.nc", f"{P2.FORC}V.nc",
                                                      "/home/danliba/data/derived/p0/PROVENANCE.json")]
    C.provenance(OUT, "P3-T3 F-M kelp_multistep", SELF, [f"{HERE}/p3_common.py", f"{HERE}/p2_common.py"], inputs,
                 f"{C.LOCK} machine --exclusive -- {C.RUN_ORACLE} python {SELF}", checks, files, "kelp",
                 dict(config=dict(kelp_config=cfg, seed=SEED, rng="numpy.random.default_rng(20131101), draws in order day, group, particle",
                                  interpretations="D-076 (3): depth drawn among depths with candidates; interior = H > 350 m and 49x49 block wet",
                                  second_run_output=f"{SCR}/kelp_traj_run2.nc (scratch, bit-identical check)"),
                      info=info, wall_s=time.time() - t_all))
    print(json.dumps(checks, indent=1, default=str))
    print("skipped", skipped)


if __name__ == "__main__":
    build()
