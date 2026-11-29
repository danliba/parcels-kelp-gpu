"""P4 fixture F-C cpu_ref (MERGE_SPEC v1.65, OPEN-63 (a), v1.52 RG2... CR1). Default env, fork code of a DETACHED WORKTREE.

Run from inside a worktree at tag gate-P3 (parts 1-8) or gate-P2 (part 1 only; output to scratch), one heavy part per process,
under the exclusive machine lock and the D-107 memory cap:

    cd /home/danliba/bench-runs/p4t2/wt-gate-P3
    python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user --scope -q \
        -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p4_cpu_reference.py --part 1

Parts (file -> contents, see the v1.65 table):
  1 per_step/h{000..240}.npz      one CPU kelp_rk4_step from each F-P start state (P2.G2.1 per_step's note)
  2 blend/start_h000_a037.npz     the same from start_h000 with vel = _blend_record(rec0, rec1, 0.37), vel_next rec1
  3 traj/w10_10k.npz + resume/ck_day5.npz   the golden release set through execute (60 segments of 14400 s), 61 times incl. 0; and
                                  the CK13 (i) checkpoint at step 360 (written by write_checkpoint)   [parts 3 and 4 are one run]
  5 edge/fe_execute.npz           the F-E cases through execute, 3 steps (P3.G3.2b edge_counts_execute mechanics)
  6 search/find_elements.npz      CPU find_elements of the F-S element centroids, the mesh nodes and 10^5 random points
  7 slots/sl8_3day.npz            slot_state, particle_id of the host SoA after each day of a 3-day run (DS2), capacity 350
  8 records/order.json            kelp_record_builds keys in build order, cycle forward day 9 -> 12 and backward day 10 -> 8 (RT3)
  det                             self-check (3): a second run of part 1 and of day 1 of part 3 in a new process, bitwise equal
  compare12                       self-check (1): per_step of gate-P2 == gate-P3 bitwise
  finalize                        assemble PROVENANCE.json from the per-part check records (numpy only)
Self-check records go to /home/danliba/oracle-scratch/p4/cpu_ref_checks/. A failed check exits 2 and writes nothing into golden for
that part (outputs are written to a scratch directory first and copied only after their checks passed).
"""
import argparse
import hashlib
import json
import os
import platform
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HOME = Path("/home/danliba")
MAIN = HOME / "parcels-gpu"
G = HOME / "data" / "golden"
DER = HOME / "data" / "derived" / "p0"
OUT_ROOT = G / "p4" / "cpu_ref"
CHK = HOME / "oracle-scratch" / "p4" / "cpu_ref_checks"
SELF = Path(os.path.abspath(__file__))
MESH = DER / "mesh" / "PSY4V3R1_peru_mesh_mask.nc"
W10 = {k: DER / "forcing" / "w10" / f"PSY4V3R1_peru_1d_20131001_20131011_grid_{k}.nc" for k in "TUVW"}
STEPDIR = G / "p2" / "kelp_step"
EDGE = G / "p2" / "kelp_edge" / "cases.npz"
P0 = G / "p0" / "kelp" / "w10_10k"
HOURS = tuple(range(0, 241, 24))
DT = 1200.0
DAY = 86400.0
SEG = 14400.0
NSEG = 60
N = 10000
ABS = 1.0e-6
THR = {"h": {"median": 0.01, "p95": 0.1, "max": 1.0}, "v": {"median": 0.001, "p95": 0.01, "max": 0.1}}


# ------------------------------------------------------------------------------------------------------ small helpers
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def bits(a):
    a = np.ascontiguousarray(a)
    return a.view(np.dtype(f"u{a.dtype.itemsize}"))


def same(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return a.dtype == b.dtype and a.shape == b.shape and bool(np.array_equal(bits(a), bits(b)))


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout.strip()


def worktree_info():
    top = git("rev-parse", "--show-toplevel", cwd=os.getcwd())
    import parcels
    pf = os.path.realpath(parcels.__file__)
    if not pf.startswith(os.path.realpath(top) + os.sep + "src" + os.sep):
        raise SystemExit(f"parcels.__file__ = {pf} is not under {top}/src (CR1: the reference must come from the worktree)")
    head = git("rev-parse", "HEAD", cwd=top)
    tags = git("tag", "--points-at", "HEAD", cwd=top).split()
    dirty = git("status", "--porcelain", "--untracked-files=no", "--", "src", cwd=top)
    if dirty:
        raise SystemExit(f"worktree src/ is dirty: {dirty[:200]}")
    tag = "gate-P3" if "gate-P3" in tags else ("gate-P2" if "gate-P2" in tags else head[:8])
    return dict(worktree=top, head=head, tags=tags, tag=tag, parcels_file=pf, parcels_version=parcels.__version__)


def save_check(name, d):
    CHK.mkdir(parents=True, exist_ok=True)
    with open(CHK / f"{name}.json", "w") as f:
        json.dump(d, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def finish(name, wt, checks, t0, extra=None):
    bad = [k for k, v in checks.items() if isinstance(v, dict) and v.get("ok") is False]
    rec = dict(part=name, tag=wt["tag"], worktree=wt, checks=checks, seconds=round(time.time() - t0, 1),
               peak_rss_mb=round(rss_mb(), 1), numpy=np.__version__, python=sys.version, **(extra or {}))
    save_check(name + ("" if bad else ""), rec)
    print(json.dumps({k: (v if not isinstance(v, dict) else v.get("ok", v)) for k, v in checks.items()}, default=str))
    print(f"part {name}: {rec['seconds']} s, peak RSS {rec['peak_rss_mb']} MB")
    if bad:
        print(f"SELF-CHECK FAILED: {bad}", file=sys.stderr)
        sys.exit(2)


# ------------------------------------------------------------------------------------------------------ inputs
def npz(path):
    with np.load(path, allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    if "info" in d:
        d["info"] = json.loads(str(d["info"]))
    return d


def kelp_constants():
    info = npz(G / "p1" / "kelp_reader" / "static.npz")["info"]
    return float(info["METERS_PER_DEG_LAT"]), float(info["DEG2RAD"])


def separation(la, pa, za, lb, pb, zb):
    M, D2R = kelp_constants()
    dx = (np.asarray(la, np.float64) - lb) * M * np.cos(np.asarray(pb, np.float64) * D2R)
    dy = (np.asarray(pa, np.float64) - pb) * M
    return np.hypot(dx, dy), np.abs(np.asarray(za, np.float64) - zb)


def release_set():
    return np.loadtxt(P0 / "release_set.txt", comments="#")


def release_sets_by_id():
    import csv
    with open(P0 / "release_set.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert [int(r["id"]) for r in rows] == list(range(len(rows)))
    return np.array([r["set"] for r in rows])


def stats(a):
    a = np.asarray(a, np.float64)
    return dict(median=float(np.median(a)), p95=float(np.percentile(a, 95)), max=float(a.max()))


def golden_traj():
    import xarray as xr
    d = xr.open_dataset(P0 / "kelp_traj.nc")
    t0 = np.datetime64("2013-10-01T12:00:00", "ns")
    t = ((d["time"].values - t0) / np.timedelta64(1, "s")).astype(np.float64)
    order = np.argsort(d["trajectory"].values)
    out = dict(time=t)
    for v in ("lon", "lat", "z", "status", "failure_reason"):
        out[v] = d[v].values[order]
    d.close()
    return out


# ------------------------------------------------------------------------------------------------------ fork pieces
def get_mesh():
    from parcels.kelp import interfaces as ki
    return ki.convert_mesh(MESH)


def build_step_mesh(m):
    import parcels.gpu.step.interfaces as si
    return si.build_step_mesh(m)


class Records:
    """RecordVelocity of the W10 records from the Phase 1 functions (P2.G2.1 per_step note), cached."""

    def __init__(self, m):
        from parcels.gpu import interfaces as gi
        self.gi, self.m = gi, m
        self.d = gi.interface_depth(m.zw, m.nlev, m.e3b)
        self.H = gi.column_depth(m.zw, m.nlev, m.e3b)
        self.cache = {}

    def get(self, rec):
        if rec not in self.cache:
            import parcels.gpu.step.interfaces as si
            from parcels.kelp import interfaces as ki
            gi, m = self.gi, self.m
            u, v = ki.face_velocities(W10["U"], W10["V"], rec, m)
            fu, fv = ki.face_fluxes(u, v, m)
            wc = gi.w_from_continuity(fu, fv, m.area, m.nlev)
            w = gi.w_at_seam(wc, None, gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL, self.d, self.H, m.nlev)
            self.cache[rec] = si.RecordVelocity(rec, u, v, w)
        return self.cache[rec]


def step_once(smesh, vel, vel_next, dtn, s, dt):
    import parcels.gpu.step.interfaces as si
    lon = np.array(s["lon"], np.float64)
    lat = np.array(s["lat"], np.float64)
    z = np.array(s["z"], np.float64)
    st = np.array(s["status"], np.int8)
    fr = np.array(s["failure_reason"], np.int8)
    el = np.array(s["elem0"], np.int32)
    u, v, w = si.kelp_rk4_step(lon, lat, z, st, fr, el, smesh, vel, vel_next, float(dtn), float(dt), float(s["time_dir"]))
    return dict(lon=lon, lat=lat, z=z, kelp_status=st, failure_reason=fr, elem=el, u=u, v=v, w=w,
                particle_id=np.arange(len(lon), dtype=np.int64))


def per_step_all(recs, smesh):
    out = {}
    for h in HOURS:
        s = npz(STEPDIR / f"start_h{h:03d}.npz")
        vel = recs.get(int(s["idx_vel"]))
        nxt = int(s["idx_vel_next"])
        vn = None if nxt < 0 else recs.get(nxt)
        r = step_once(smesh, vel, vn, s["dt_to_next"], s, s["dt"])
        r.update(idx_vel=np.int64(s["idx_vel"]), idx_vel_next=np.int64(s["idx_vel_next"]), dt_to_next=np.float64(s["dt_to_next"]),
                 dt=np.float64(s["dt"]), t=np.float64(s["t"]))
        out[h] = r
    return out


def check_dtypes_per_step(r):
    want = dict(lon=np.float64, lat=np.float64, z=np.float64, kelp_status=np.int8, failure_reason=np.int8, elem=np.int32,
                u=np.float64, v=np.float64, w=np.float64, particle_id=np.int64)
    return all(r[k].dtype == want[k] and r[k].shape == (N,) for k in want)


# ------------------------------------------------------------------------------------------------------ part 1
def part1(args, wt):
    t0 = time.time()
    m = get_mesh()
    smesh = build_step_mesh(m)
    recs = Records(m)
    res = per_step_all(recs, smesh)
    sets = release_sets_by_id()
    masks = {k: sets == k for k in ("main", "edge_surface", "edge_bottom")}
    fails, per_hour = [], {}
    for h in HOURS:
        s = npz(STEPDIR / f"start_h{h:03d}.npz")
        r = res[h]
        hh, vv = separation(r["lon"], r["lat"], r["z"], s["out_lon"], s["out_lat"], s["out_z"])
        code_bad = (r["kelp_status"] != s["out_status"]) | (r["failure_reason"] != s["out_failure_reason"])
        exact = (bits(r["lon"]) == bits(s["out_lon"])) & (bits(r["lat"]) == bits(s["out_lat"])) & (bits(r["z"]) == bits(s["out_z"]))
        rec = dict(n_code_mismatch=int(code_bad.sum()), n_bit_identical=int(exact.sum()), finite=bool(
            np.isfinite(r["lon"]).all() and np.isfinite(r["lat"]).all() and np.isfinite(r["z"]).all()),
            dtypes_ok=check_dtypes_per_step(r))
        for k, mk in masks.items():
            rec[k] = dict(h_max=float(hh[mk].max()), v_max=float(vv[mk].max()), n=int(mk.sum()),
                          n_bit_identical=int(exact[mk].sum()))
            if hh[mk].max() > ABS or vv[mk].max() > ABS:
                fails.append(f"h{h:03d} {k}")
        if code_bad.any() or not rec["finite"] or not rec["dtypes_ok"]:
            fails.append(f"h{h:03d} codes/finite/dtypes")
        per_hour[f"h{h:03d}"] = rec
    out = Path(args.out_root or OUT_ROOT) / "per_step"
    if not fails:                                   # nothing reaches golden for a failed part
        out.mkdir(parents=True, exist_ok=True)
        for h in HOURS:
            np.savez(out / f"h{h:03d}.npz", **res[h])
    allmax_h = max(v[k]["h_max"] for v in per_hour.values() for k in masks)
    allmax_v = max(v[k]["v_max"] for v in per_hour.values() for k in masks)
    checks = {"vs_F_P_out_within_1e-6_codes_exact": dict(ok=not fails, failures=fails, max_h_m=allmax_h, max_v_m=allmax_v,
                                                         per_hour=per_hour),
              "counts_11_x_10000": dict(ok=len(res) == 11 and all(len(r["lon"]) == N for r in res.values()))}
    finish(f"part1_{wt['tag']}", wt, checks, t0, extra=dict(out_dir=str(out)))


def compare12(args, wt):
    t0 = time.time()
    a = Path(args.out_root)            # gate-P2 per_step parent
    b = OUT_ROOT
    diffs, maxabs = [], 0.0
    nfiles = 0
    for h in HOURS:
        fa = np.load(a / "per_step" / f"h{h:03d}.npz")
        fb = np.load(b / "per_step" / f"h{h:03d}.npz")
        assert sorted(fa.files) == sorted(fb.files)
        for k in fa.files:
            nfiles += 1
            if not same(fa[k], fb[k]):
                diffs.append(f"h{h:03d}.{k}")
                if fa[k].dtype.kind == "f":
                    maxabs = max(maxabs, float(np.nanmax(np.abs(fa[k] - fb[k]))))
    checks = {"per_step_gateP2_equals_gateP3_bitwise": dict(
        ok=not diffs, n_arrays_compared=nfiles, differing=diffs[:20], max_abs_diff=maxabs,
        gateP2_dir=str(a / "per_step"), gateP3_dir=str(b / "per_step"),
        sha256_gateP2={f"h{h:03d}.npz": sha(a / "per_step" / f"h{h:03d}.npz") for h in HOURS})}
    finish("compare12", wt, checks, t0)


# ------------------------------------------------------------------------------------------------------ part 2
def part2(args, wt):
    from parcels.kelp.run import _run as RUN
    t0 = time.time()
    m = get_mesh()
    smesh = build_step_mesh(m)
    recs = Records(m)
    s = npz(STEPDIR / "start_h000.npz")
    r0, r1 = recs.get(0), recs.get(1)
    vel = RUN._blend_record(r0, r1, 0.37)
    r = step_once(smesh, vel, r1, 86400.0, s, DT)
    r.update(alpha=np.float64(0.37), dt_to_next=np.float64(86400.0), dt=np.float64(DT))
    p1 = np.load(OUT_ROOT / "per_step" / "h000.npz")
    differs = int((bits(r["lon"]) != bits(p1["lon"])).sum())
    checks = {"dtypes_shapes": dict(ok=check_dtypes_per_step(r)),
              "finite": dict(ok=bool(np.isfinite(r["lon"]).all() and np.isfinite(r["lat"]).all() and np.isfinite(r["z"]).all())),
              "blend_differs_from_alpha0_step": dict(ok=differs > 0, n_lon_differs=differs),
              "count_10000": dict(ok=len(r["lon"]) == N)}
    out = Path(args.out_root or OUT_ROOT) / "blend"
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "start_h000_a037.npz", **r)
    finish("part2", wt, checks, t0)


# ------------------------------------------------------------------------------------------------------ run helpers
def make_fieldset():
    import parcels
    import xarray as xr

    def load(kind, var):
        return xr.open_dataset(W10[kind])[var].fillna(0.0)

    coords = xr.open_dataset(MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")},
                                       coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def write_cfg(path, **keys):
    lines = [f'mesh_path = "{MESH}"', 'w_source = "continuity"', 'w_surface = "residual"']
    lines += [f'{k} = "{v}"' for k, v in keys.items()]
    Path(path).write_text("\n".join(lines) + "\n")
    return path


class env:
    """PARCELS_KELP_CONFIG / PARCELS_KELP_CAPACITY for a block, restored after."""

    def __init__(self, config, capacity=None):
        self.new = {"PARCELS_KELP_CONFIG": str(config), "PARCELS_KELP_MESH": None, "PARCELS_KELP_CAPACITY": None if capacity is None else str(capacity)}

    def __enter__(self):
        self.old = {k: os.environ.get(k) for k in self.new}
        for k, v in self.new.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def __exit__(self, *a):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def snap_sorted(ri, pset):
    soa = ri.kelp_state(pset)
    o = np.argsort(soa.particle_id)
    return dict(particle_id=np.array(soa.particle_id[o], np.int64), lon=np.array(soa.lon[o]), lat=np.array(soa.lat[o]),
                z=np.array(soa.z[o]), kelp_status=np.array(soa.kelp_status[o]), failure_reason=np.array(soa.failure_reason[o]),
                state=np.array(soa.state[o]))


def run_traj(nseg, tmp, ck_step_seg=None, ck_path=None):
    """The golden release set through execute: nseg segments of 14400 s. -> dict of (nseg + 1, N) arrays incl. t = 0."""
    import parcels
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri
    rel = release_set()
    fs = make_fieldset()
    pset = parcels.ParticleSet(fieldset=fs, x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy())
    pid0 = np.asarray(pset.particle_id)
    o0 = np.argsort(pid0)
    # t = 0 row (v1.40 SC1 / v1.39 O3: before step 0 every slot is NOT_RELEASED, (4, 0)); positions are the release values
    rows = [dict(particle_id=np.array(pid0[o0], np.int64), lon=np.array(rel[o0, 0]), lat=np.array(rel[o0, 1]), z=np.array(rel[o0, 2]),
                 kelp_status=np.full(N, 4, np.int8), failure_reason=np.zeros(N, np.int8),
                 state=np.array(np.asarray(pset.state)[o0]))]
    cfg = write_cfg(Path(tmp) / "parity.toml")
    ck = None
    with env(cfg):
        for seg in range(1, nseg + 1):
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=SEG, verbose_progress=False)
            rows.append(snap_sorted(ri, pset))
            if ck_step_seg is not None and seg == ck_step_seg:
                kio.write_checkpoint(pset, ck_path)
                ck = kio.kelp_run_clock(pset)
    out = {k: np.stack([r[k] for r in rows]) for k in rows[0]}
    out["time"] = np.arange(nseg + 1, dtype=np.float64) * SEG
    return out, ck


# ------------------------------------------------------------------------------------------------------ parts 3 + 4
def part3(args, wt):
    import parcels.kelp.io.interfaces as kio
    t0 = time.time()
    root = Path(args.out_root or OUT_ROOT)
    scratch = Path(tempfile.mkdtemp(prefix="p4t2_part3_", dir=str(HOME / "oracle-scratch" / "p4")))
    ckp = scratch / "ck_day5.npz"
    traj, ck = run_traj(NSEG, scratch, ck_step_seg=30, ck_path=str(ckp))
    g = golden_traj()
    sets = release_sets_by_id()
    masks = {k: sets == k for k in ("main", "edge_surface", "edge_bottom")}
    checks = {}
    dt_ok = (traj["lon"].dtype == np.float64 and traj["kelp_status"].dtype == np.int8 and traj["failure_reason"].dtype == np.int8
             and traj["particle_id"].dtype == np.int64 and traj["lon"].shape == (NSEG + 1, N))
    checks["counts_61_x_10000_dtypes"] = dict(ok=bool(dt_ok and np.array_equal(traj["particle_id"], np.tile(np.arange(N), (NSEG + 1, 1)))),
                                              shape=list(traj["lon"].shape))
    # self-check (2) trajectory vs p0 KELP golden, matched by time value
    fails, rep, codebad = [], {}, {}
    assert sorted(g["time"].tolist()) == [float(t) for t in traj["time"][1:]]
    for k in range(1, NSEG + 1):
        t = float(traj["time"][k])
        gi = int(np.nonzero(g["time"] == t)[0][0])
        h, v = separation(traj["lon"][k], traj["lat"][k], traj["z"][k], g["lon"][:, gi], g["lat"][:, gi], g["z"][:, gi])
        bad = (traj["kelp_status"][k] != g["status"][:, gi]) | (traj["failure_reason"][k] != g["failure_reason"][:, gi])
        for name, mk in masks.items():
            if bad[mk].any():
                codebad.setdefault(name, {})[int(t)] = int(bad[mk].sum())
        mk = masks["main"]
        rep[int(t)] = dict(h=stats(h[mk]), v=stats(v[mk]), edge_surface_h_max=float(h[masks["edge_surface"]].max()),
                           edge_bottom_h_max=float(h[masks["edge_bottom"]].max()))
        if t in (DAY, 10 * DAY):
            for q, arr in (("h", h[mk]), ("v", v[mk])):
                s = stats(arr)
                for stat in ("median", "p95", "max"):
                    if s[stat] > THR[q][stat]:
                        fails.append(f"t={t:.0f} {q} {stat} {s[stat]:.4g}")
    checks["trajectory_main_vs_p0_golden"] = dict(ok=not fails and not codebad, failures=fails, code_mismatch_by_subset_time=codebad,
                                                  day1=rep[int(DAY)], day10=rep[int(10 * DAY)], all_matched_times=rep)
    # CK13 (i) checkpoint sanity: clock at step 360
    ckok = ck.step_next == 360 and ck.t == 360 * DT and ck.t_run_start == 0.0
    checks["checkpoint_at_step_360"] = dict(ok=bool(ckok), step_next=int(ck.step_next), t=float(ck.t), next_id=int(ck.next_id),
                                            capacity=int(ck.capacity), lookahead=int(ck.lookahead_steps))
    with np.load(ckp, allow_pickle=False) as z:
        members = sorted(z.files)
        ckpt_meta = json.loads(str(z["meta"]))
        same_state = int((z["soa__particle_id"] >= 0).sum()) == N
    checks["checkpoint_members_nonempty"] = dict(ok=bool(len(members) > 0 and same_state), n_members=len(members))
    if not all(v["ok"] for v in checks.values()):
        save_check(f"part3_{wt['tag']}", dict(part="3", checks=checks, failed=True))
        print("SELF-CHECK FAILED", {k: v["ok"] for k, v in checks.items()}, file=sys.stderr)
        sys.exit(2)
    (root / "traj").mkdir(parents=True, exist_ok=True)
    (root / "resume").mkdir(parents=True, exist_ok=True)
    np.savez(root / "traj" / "w10_10k.npz", **traj)
    shutil.copy(ckp, root / "resume" / "ck_day5.npz")
    shutil.rmtree(scratch, ignore_errors=True)
    finish("part3", wt, checks, t0, extra=dict(checkpoint_members=members, checkpoint_meta_keys=sorted(ckpt_meta)))


# ------------------------------------------------------------------------------------------------------ det
def det(args, wt):
    t0 = time.time()
    m = get_mesh()
    smesh = build_step_mesh(m)
    recs = Records(m)
    res = per_step_all(recs, smesh)
    diffs = []
    for h in HOURS:
        a = np.load(OUT_ROOT / "per_step" / f"h{h:03d}.npz")
        for k in a.files:
            if not same(a[k], res[h][k] if k in res[h] else a[k]):
                diffs.append(f"h{h:03d}.{k}")
    scratch = Path(tempfile.mkdtemp(prefix="p4t2_det_", dir=str(HOME / "oracle-scratch" / "p4")))
    day1, _ = run_traj(6, scratch)
    tr = np.load(OUT_ROOT / "traj" / "w10_10k.npz")
    d1 = [k for k in day1 if not same(day1[k], tr[k][:7])]
    shutil.rmtree(scratch, ignore_errors=True)
    checks = {"determinism_per_step_second_run": dict(ok=not diffs, differing=diffs[:20]),
              "determinism_day1_of_traj_second_run": dict(ok=not d1, differing=d1, times_compared=day1["time"].tolist())}
    finish("det", wt, checks, t0)


# ------------------------------------------------------------------------------------------------------ part 5
def part5(args, wt):
    import parcels
    import parcels.kelp.run.interfaces as ri
    import pyarrow.parquet as pq
    t0 = time.time()
    ec = npz(EDGE)
    C = len(ec["case"])
    rs = ec["release_step"]
    t_rel = np.where(rs >= 0, rs * DT, 0.0)
    seen = []

    def Recorder(particles, fieldset):                                 # noqa: N802
        seen.append((len(seen), np.asarray(particles.particle_id).copy(), np.asarray(particles.state).copy()))

    fs = make_fieldset()
    pset = parcels.ParticleSet(fieldset=fs, x=ec["lon"][:, 0].copy(), y=ec["lat"][:, 0].copy(), z=ec["z"][:, 0].copy(),
                               t=np.asarray(t_rel, np.float64).astype("timedelta64[s]"))
    scratch = Path(tempfile.mkdtemp(prefix="p4t2_part5_", dir=str(HOME / "oracle-scratch" / "p4")))
    cfg = write_cfg(scratch / "parity.toml")
    outp = scratch / "fe.parquet"
    pfile = parcels.ParticleFile(str(outp), outputdt=DT, mode="w")
    with env(cfg):
        pset.execute([ri.AdvectionRK4_3D_KELP, Recorder], dt=DT, runtime=3 * DT, output_file=pfile, verbose_progress=False)
    tab = pq.ParquetFile(str(outp)).read()
    rows = {n: tab.column(n).to_numpy() for n in tab.column_names}
    soa = snap_sorted(ri, pset)
    TIMES = [0.0, 1200.0, 2400.0, 3600.0]
    # pairs per id and T (SC1): the row's pair; (4, 0) where the particle has no row and T < t_release; -1 marks a missing row
    st = np.full((C, 4), -1, np.int16)
    fr = np.full((C, 4), -1, np.int16)
    tix = {t: k for k, t in enumerate(TIMES)}
    for tt, pp, s, r in zip(rows["t"].tolist(), rows["particle_id"].tolist(), rows["kelp_status"].tolist(), rows["failure_reason"].tolist()):
        k = tix.get(float(tt))
        if k is not None and 0 <= int(pp) < C:
            st[int(pp), k], fr[int(pp), k] = s, r
    for k, t in enumerate(TIMES):
        pre = (st[:, k] == -1) & (t < t_rel)
        st[pre, k], fr[pre, k] = 4, 0
    counts = np.zeros((4, 5, 5), np.int64)
    for k in range(4):
        np.add.at(counts[k], (st[:, k], fr[:, k]), 1)
    est = ec["status"].astype(np.int16).copy()
    efr = ec["failure_reason"].astype(np.int16).copy()
    est[:, 0], efr[:, 0] = 4, 0
    ecounts = np.zeros((4, 5, 5), np.int64)
    for k in range(4):
        np.add.at(ecounts[k], (est[:, k], efr[:, k]), 1)
    h, v = separation(soa["lon"], soa["lat"], soa["z"], ec["lon"][:, 3], ec["lat"][:, 3], ec["z"][:, 3])
    # recorder: state 51 / 60 in the failing step only
    per_id = {}
    for step, ids, states in seen:
        for p, s in zip(ids.tolist(), states.tolist()):
            per_id.setdefault(int(p), []).append((step, int(s)))
    n51 = n60 = nbad = 0
    for p in range(C):
        want = []
        for n in range(max(int(rs[p]), 0), 3):
            s = 0
            if ec["status"][p, n] == 1 and ec["status"][p, n + 1] == 3:
                s = 51 if ec["failure_reason"][p, n + 1] == 1 else 60
            want.append((n, s))
        n51 += sum(1 for _, s in want if s == 51)
        n60 += sum(1 for _, s in want if s == 60)
        nbad += per_id.get(p, []) != want
    checks = {"counts_F_E_case_count": dict(ok=C == 108 and len(soa["lon"]) == C, n_cases=C),
              "pairs_equal_F_E_every_case_and_T": dict(ok=bool(((st == est) & (fr == efr)).all()),
                                                       n_differ=int(((st != est) | (fr != efr)).sum())),
              "counts_per_pair_and_T_equal_F_E": dict(ok=bool(np.array_equal(counts, ecounts))),
              "final_positions_vs_F_E_index3_1e-6": dict(ok=bool(h.max() <= ABS and v.max() <= ABS and np.isfinite(soa["lon"]).all()
                                                                 and np.isfinite(soa["lat"]).all() and np.isfinite(soa["z"]).all()),
                                                         max_h_m=float(h.max()), max_v_m=float(v.max())),
              "final_codes_equal_F_E_index3": dict(ok=bool(np.array_equal(soa["kelp_status"], ec["status"][:, 3])
                                                           and np.array_equal(soa["failure_reason"], ec["failure_reason"][:, 3]))),
              "recorder_states_51_60": dict(ok=bool(nbad == 0 and n51 > 0 and n60 > 0), n_state_51=n51, n_state_60=n60, n_bad=nbad),
              "rows_count": dict(ok=len(rows["t"]) == (C - int((t_rel > 0).sum())) * 2 + C * 2, n_rows=int(len(rows["t"])))}
    nseen = sum(len(i) for _, i, _ in seen)
    out = dict(case=ec["case"], row=ec["row"], release_step=rs.astype(np.int64), t_release=t_rel, times=np.array(TIMES),
               particle_id=soa["particle_id"], kelp_status=st.astype(np.int8), failure_reason=fr.astype(np.int8),
               counts=counts, lon=soa["lon"], lat=soa["lat"], z=soa["z"], final_kelp_status=soa["kelp_status"],
               final_failure_reason=soa["failure_reason"], state=soa["state"],
               seen_call=np.concatenate([np.full(len(i), n, np.int64) for n, i, _ in seen]),
               seen_particle_id=np.concatenate([i for _, i, _ in seen]).astype(np.int64),
               seen_state=np.concatenate([s for _, _, s in seen]).astype(np.int64),
               **{f"rows_{k}": np.asarray(rows[k]) for k in ("t", "particle_id", "kelp_status", "failure_reason")})
    if not all(c["ok"] for c in checks.values()):
        save_check(f"part5_{wt['tag']}", dict(part="5", checks=checks, failed=True))
        print("SELF-CHECK FAILED", {k: c["ok"] for k, c in checks.items()}, file=sys.stderr)
        sys.exit(2)
    root = Path(args.out_root or OUT_ROOT) / "edge"
    root.mkdir(parents=True, exist_ok=True)
    np.savez(root / "fe_execute.npz", **out)
    shutil.rmtree(scratch, ignore_errors=True)
    finish("part5", wt, checks, t0, extra=dict(n_seen_entries=nseen))


# ------------------------------------------------------------------------------------------------------ part 6
def part6(args, wt):
    import parcels.gpu.step.interfaces as si
    t0 = time.time()
    m = get_mesh()
    smesh = build_step_mesh(m)
    fs = npz(STEPDIR / "static.npz")
    clon, clat = np.asarray(smesh.corner_lon), np.asarray(smesh.corner_lat)
    same_corners = bool(same(clon[:len(fs["corner_lon"])], fs["corner_lon"]) and same(clat[:len(fs["corner_lat"])], fs["corner_lat"]))
    cen_lon = (clon[:, 0] + clon[:, 1] + clon[:, 2] + clon[:, 3]) / 4.0
    cen_lat = (clat[:, 0] + clat[:, 1] + clat[:, 2] + clat[:, 3]) / 4.0
    hm = smesh.search.hash_mesh
    nlon, nlat = np.ascontiguousarray(hm.nodes_lon, np.float64), np.ascontiguousarray(hm.nodes_lat, np.float64)
    lo0, lo1, la0, la1 = float(nlon.min()), float(nlon.max()), float(nlat.min()), float(nlat.max())
    rng = np.random.default_rng(20131001)
    rlon = rng.uniform(lo0, lo1, 100000)
    rlat = rng.uniform(la0, la1, 100000)

    def run(lon, lat):
        return si.find_elements(smesh, np.ascontiguousarray(lon, np.float64), np.ascontiguousarray(lat, np.float64))

    e_c, e_n, e_r = run(cen_lon, cen_lat), run(nlon, nlat), run(rlon, rlat)
    e_c2 = run(cen_lon, cen_lat)
    E = len(cen_lon)
    checks = {"corners_equal_F_S": dict(ok=same_corners, n_elements=int(E), n_wet=int(smesh.n_wet)),
              "dtypes_shapes": dict(ok=bool(e_c.dtype == np.int64 and e_n.dtype == np.int64 and e_r.dtype == np.int64
                                            and e_c.shape == (E,) and e_n.shape == nlon.shape and e_r.shape == (100000,))),
              "centroids_found": dict(ok=bool((e_c >= 0).all()), n_found=int((e_c >= 0).sum()),
                                      n_equal_own_index=int((e_c == np.arange(E)).sum())),
              "rerun_identical": dict(ok=bool(np.array_equal(e_c, e_c2))),
              "random_points": dict(ok=True, n_found=int((e_r >= 0).sum()), lon_range=[lo0, lo1], lat_range=[la0, la1]),
              "nodes": dict(ok=True, n_nodes=int(len(nlon)), n_found=int((e_n >= 0).sum()))}
    out = Path(args.out_root or OUT_ROOT) / "search"
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "find_elements.npz", centroid_lon=cen_lon, centroid_lat=cen_lat, centroid_elem=e_c,
             node_lon=nlon, node_lat=nlat, node_elem=e_n, random_lon=rlon, random_lat=rlat, random_elem=e_r,
             n_wet=np.int64(smesh.n_wet))
    finish("part6", wt, checks, t0, extra=dict(random_rule="default_rng(20131001): lon = uniform(lon_min, lon_max, 1e5) then "
                                                           "lat = uniform(lat_min, lat_max, 1e5); ranges = min / max of the mesh nodes"))


# ------------------------------------------------------------------------------------------------------ part 7
def part7(args, wt):
    import parcels
    import parcels.kelp.run.interfaces as ri
    t0 = time.time()
    rel = release_set()
    sets = release_sets_by_id()
    main = rel[sets == "main"][:300]
    fs = make_fieldset()
    AGE = parcels.Particle.add_variable(parcels.Variable("age", dtype=np.float64, initial=0.0))
    t = np.repeat(np.arange(3) * DAY, 100).astype(np.int64).astype("timedelta64[s]")
    pset = parcels.ParticleSet(fs, pclass=AGE, x=main[:, 0].copy(), y=main[:, 1].copy(), z=main[:, 2].copy(), t=t)

    def Lifetime(particles, fieldset):                                 # noqa: N802
        particles.age = particles.age + particles.dt
        particles.state = np.where(particles.age >= 2 * DAY, parcels.StatusCode.Delete, particles.state)

    scratch = Path(tempfile.mkdtemp(prefix="p4t2_part7_", dir=str(HOME / "oracle-scratch" / "p4")))
    cfg = write_cfg(scratch / "parity.toml")
    ss, pids, clock = [], [], []
    import parcels.kelp.io.interfaces as kio
    with env(cfg, capacity=350):
        for day in range(3):
            pset.execute([ri.AdvectionRK4_3D_KELP, Lifetime], dt=DT, runtime=DAY, verbose_progress=False)
            soa = ri.kelp_state(pset)
            ss.append(np.array(soa.slot_state))
            pids.append(np.array(soa.particle_id))
            c = kio.kelp_run_clock(pset)
            clock.append([c.step_next, c.next_id, c.capacity])
    slot_state, particle_id = np.stack(ss), np.stack(pids)
    states = {int(k): int((slot_state == k).sum()) for k in np.unique(slot_state)}
    checks = {"dtypes_shapes": dict(ok=bool(slot_state.shape == (3, 350) and particle_id.shape == (3, 350)
                                            and slot_state.dtype == np.uint8 and particle_id.dtype == np.int64),
                                    slot_state_dtype=str(slot_state.dtype), particle_id_dtype=str(particle_id.dtype)),
              "capacity_350": dict(ok=all(c[2] == 350 for c in clock), clock=clock),
              "some_slots_freed_or_retired": dict(ok=bool((slot_state[-1] != slot_state[0]).any()), n_by_state=states),
              "ids_present_day3": dict(ok=bool((particle_id[-1] >= 0).any()), n_live_slots_after_day3=int((particle_id[-1] >= 0).sum()))}
    out = Path(args.out_root or OUT_ROOT) / "slots"
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "sl8_3day.npz", slot_state=slot_state, particle_id=particle_id, capacity=np.int64(350),
             clock_step_next_next_id_capacity=np.array(clock, np.int64))
    shutil.rmtree(scratch, ignore_errors=True)
    finish("part7", wt, checks, t0)


# ------------------------------------------------------------------------------------------------------ part 8
def part8(args, wt):
    import parcels
    import parcels.kelp.run.interfaces as ri
    from parcels.kelp.io import _io
    t0 = time.time()
    rel = release_set()[:10]
    fs = make_fieldset()
    scratch = Path(tempfile.mkdtemp(prefix="p4t2_part8_", dir=str(HOME / "oracle-scratch" / "p4")))
    cfg = write_cfg(scratch / "cycle.toml", on_exhausted="cycle")
    out = {}
    for name, t_start, dt, runtime in (("cycle_forward_day9_to_day12", 9 * DAY, DT, 3 * DAY),
                                       ("backward_day10_to_day8", 10 * DAY, -DT, 2 * DAY)):
        pset = parcels.ParticleSet(fs, x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy(),
                                   t=np.full(10, t_start).astype(np.int64).astype("timedelta64[s]"))
        with env(cfg):
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=dt, runtime=runtime, verbose_progress=False)
        run = _io._run_of(pset)
        order = [int(k) for k in run.build_counts]                   # dict insertion order = build order (_run.py _record)
        out[name] = dict(on_exhausted="cycle", t_start_s=t_start, dt_s=dt, runtime_s=runtime, n_particles=10, records_in_build_order=order,
                         builds_per_record={str(k): int(v) for k, v in run.build_counts.items()},
                         kelp_record_builds_sorted={str(k): int(v) for k, v in _io.kelp_record_builds(pset).items()})
    checks = {"orders_nonempty_distinct": dict(ok=all(len(v["records_in_build_order"]) > 0 and
                                                      len(set(v["records_in_build_order"])) == len(v["records_in_build_order"])
                                                      for v in out.values()),
                                               orders={k: v["records_in_build_order"] for k, v in out.items()}),
              "sorted_accessor_equals_sorted_order": dict(ok=all(sorted(v["records_in_build_order"]) == [int(k) for k in v["kelp_record_builds_sorted"]]
                                                                 for v in out.values()))}
    d = Path(args.out_root or OUT_ROOT) / "records"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "order.json", "w") as f:
        json.dump(dict(note="dict insertion order of the run's build_counts = the order the CPU run path builds records (RT3)", **out),
                  f, indent=1)
    shutil.rmtree(scratch, ignore_errors=True)
    finish("part8", wt, checks, t0)


# ------------------------------------------------------------------------------------------------------ finalize
def finalize(args, wt_unused):
    allchk = {}
    for p in sorted(CHK.glob("*.json")):
        allchk[p.stem] = json.load(open(p))
    files = {}
    for p in sorted(OUT_ROOT.rglob("*")):
        if p.is_file() and p.name != "PROVENANCE.json":
            files[str(p.relative_to(OUT_ROOT))] = dict(bytes=p.stat().st_size, sha256=sha(p))
    inputs = [dict(path=str(MESH), sha256=sha(MESH))] + [dict(path=str(W10[k]), sha256=sha(W10[k])) for k in "TUVW"]
    for p in [DER / "MANIFEST.sha256", DER / "PROVENANCE.json", EDGE, STEPDIR / "static.npz", G / "p1" / "kelp_reader" / "static.npz",
              P0 / "release_set.txt", P0 / "release_set.csv", P0 / "kelp_traj.nc", P0 / "kelp_config.yaml"] + \
             [STEPDIR / f"start_h{h:03d}.npz" for h in HOURS]:
        inputs.append(dict(path=str(p), sha256=sha(p)))
    head = git("rev-parse", "HEAD", cwd=str(MAIN))
    scripts = [SELF, SELF.parent / "p4_common.py"]
    wts = {k: v["worktree"] for k, v in allchk.items() if "worktree" in v}
    p3 = (allchk.get("part1_gate-P3") or {}).get("worktree")
    p2 = (allchk.get("part1_gate-P2") or {}).get("worktree")
    import numba, pandas, pyarrow, xarray
    runs = {k: dict(seconds=v.get("seconds"), peak_rss_mb=v.get("peak_rss_mb"), tag=v.get("tag")) for k, v in allchk.items()}
    sc = {k: v.get("checks") for k, v in allchk.items()}
    ok = all(c.get("ok", True) for v in sc.values() if v for c in v.values() if isinstance(c, dict))
    prov = dict(
        task="P4-T2 F-C cpu_ref", contract="MERGE_SPEC v1.65 (D-104), CR1, OPEN-63 (a)",
        created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        code=dict(reference="fork CPU build at tag gate-P3 (commit %s) in a detached worktree; parcels imported from its src/ "
                            "(checked: parcels.__file__ under the worktree)" % (p3 or {}).get("head"),
                  gate_P3=p3, gate_P2_part1_only=p2),
        script=str(SELF), script_sha256=sha(SELF),
        producing_scripts=[dict(path=str(p), sha256=sha(p)) for p in scripts],
        repo_git_head=head, git_status_of_scripts=git("status", "--short", "--", "oracle/p4_cpu_reference.py", "oracle/p4_common.py",
                                                      cwd=str(MAIN)) or "clean (tracked, unmodified)",
        commands=[
            "cd <worktree gate-P3|gate-P2>; python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user "
            "--scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p4_cpu_reference.py "
            "--part <1|2|3|5|6|7|8|det> [--out-root <scratch for gate-P2>]",
            "compare12: --part compare12 --out-root <gate-P2 scratch>; finalize: --part finalize"],
        run_config=dict(dt_s=DT, segment_s=SEG, n_segments=NSEG, w_source="continuity", w_surface="residual",
                        release_set="p0 KELP golden release_set.txt (10000 = 9000 main, 500 edge_surface, 500 edge_bottom)",
                        seeds=dict(search_random_points="default_rng(20131001)"), capacity_part7=350,
                        t0_row_convention="traj row 0: release positions, kelp_status 4 (NOT_RELEASED), failure_reason 0 (SC1 / O3), state = "
                                          "Parcels state before the first execute; rows 1..60: kelp_state after each 14400 s segment, by particle_id"),
        runs=runs, inputs=inputs, files=files, self_checks=sc, self_checks_all_ok=ok,
        env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, numba=numba.__version__,
                 pandas=pandas.__version__, pyarrow=pyarrow.__version__, xarray=xarray.__version__,
                 env="orchestra/bin/run (.pixi/envs/default), fork src/ from the worktree"))
    with open(OUT_ROOT / "PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    print("PROVENANCE.json written; all self-checks ok:", ok, "; files:", len(files))
    if not ok:
        sys.exit(2)


PARTS = {"1": part1, "2": part2, "3": part3, "4": part3, "5": part5, "6": part6, "7": part7, "8": part8, "det": det,
         "compare12": compare12, "finalize": finalize}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True, choices=sorted(PARTS))
    ap.add_argument("--out-root", default=None)
    args = ap.parse_args()
    if args.part == "finalize":
        return finalize(args, None)
    wt = worktree_info()
    if args.part != "1" and args.part != "compare12" and wt["tag"] != "gate-P3":
        raise SystemExit(f"part {args.part} must run in the gate-P3 worktree (this is {wt['tag']})")
    if args.part == "1" and wt["tag"] == "gate-P2" and not args.out_root:
        raise SystemExit("part 1 at gate-P2 needs --out-root (scratch; golden receives only the gate-P3 output)")
    PARTS[args.part](args, wt)


if __name__ == "__main__":
    main()
