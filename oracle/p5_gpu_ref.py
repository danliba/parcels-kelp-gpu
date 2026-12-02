"""P5-O1 fixture F-G ~/data/golden/p5/gpu_ref/ (MERGE_SPEC v1.78 F-G; v1.58 CR1-CR8, v1.59 RR1-RR4). Default env, fork GPU build of a DETACHED
WORKTREE at tag gate-P4 (parcels imported from its src/, asserted). Reproduces the frozen P4 tests' run setup by importing the tests' own helpers
from the worktree (tests/contract/p2lib.py, gpu/_gpulib.py, gpu/_g42lib.py at gate-P4); nothing of the tests is modified.

GPU runs only under the gpu lock, one at a time, with the D-107 memory cap:

    cd /home/danliba/bench-runs/p5o1/wt-gate-P4
    python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G \
        orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_gpu_ref.py --part <day10 --run 1|day10 --run 2|restart|rng>
    ... orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_gpu_ref.py --part finalize

day10   : test_g41_trajectory.gpu_run(): the W10 10k golden release set, 60 segments of 14400 s (dt 1200 s) on PARCELS_KELP_DEVICE = cuda with the parity
          config; the host state by particle_id after each segment (60 x 10000) and the final kelp_state. Saved per run (run1, run2).
restart : the G4.2 case (i) driver chain of test_g42_restart.py (tests/contract/runloop/scripts/ck13_driver.py, separate processes, PARCELS_KELP_DEVICE =
          cuda): U (unbroken 720 steps), i1 (0 -> 360, checkpoint), i2 (360 -> 720 resumed). Keeps i2's final state dump (+ U's) and the Parquet files.
rng     : the GPU hash / uniforms / normals of the F-R keys (test_g42_rng.py gpu_twin()).
finalize: PROVENANCE.json (+ the day10 vs F-C self-check) from the check records.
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
OUT = G / "p5" / "gpu_ref"
SCR = HOME / "oracle-scratch" / "p5" / "gpu_ref"
CHK = SCR / "checks"
SELF = Path(os.path.abspath(__file__))
TAG_WANT = "gate-P4"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout.strip()


def wt_info():
    top = git("rev-parse", "--show-toplevel", cwd=os.getcwd())
    import parcels
    pf = os.path.realpath(parcels.__file__)
    if not pf.startswith(os.path.realpath(top) + os.sep + "src" + os.sep):
        raise SystemExit(f"parcels.__file__ = {pf} is not under {top}/src")
    head = git("rev-parse", "HEAD", cwd=top)
    tags = git("tag", "--points-at", "HEAD", cwd=top).split()
    if TAG_WANT not in tags:
        raise SystemExit(f"worktree HEAD {head} is not tagged {TAG_WANT}: {tags}")
    if git("status", "--porcelain", "--untracked-files=no", "--", "src", cwd=top):
        raise SystemExit("worktree src/ is dirty")
    return dict(worktree=top, head=head, tags=tags, parcels_file=pf, parcels_version=parcels.__version__)


def save_check(name, d):
    CHK.mkdir(parents=True, exist_ok=True)
    with open(CHK / f"{name}.json", "w") as f:
        json.dump(d, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def rss():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)


def gpu_env():
    import numba
    from numba import cuda
    d = dict(numba=numba.__version__, python=sys.version, platform=platform.platform(), numpy=np.__version__)
    try:
        import importlib.metadata as md
        d["numba_cuda"] = md.version("numba-cuda")
    except Exception as e:  # noqa: BLE001
        d["numba_cuda"] = f"unavailable: {e}"
    try:
        d["cuda_runtime"] = ".".join(map(str, cuda.runtime.get_version()))
    except Exception as e:  # noqa: BLE001
        d["cuda_runtime"] = f"unavailable: {e}"
    try:
        d["cuda_driver_version"] = ".".join(map(str, cuda.driver.driver.get_version())) if hasattr(cuda.driver, "driver") else None
    except Exception as e:  # noqa: BLE001
        d["cuda_driver_version"] = f"unavailable: {e}"
    dev = cuda.get_current_device()
    d["gpu_name"] = dev.name.decode() if isinstance(dev.name, bytes) else str(dev.name)
    d["compute_capability"] = list(dev.compute_capability)
    q = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"], capture_output=True, text=True)
    d["nvidia_smi"] = q.stdout.strip()
    d["nvidia_smi_cuda_version_line"] = [ln.strip() for ln in subprocess.run(["nvidia-smi"], capture_output=True, text=True).stdout.splitlines()
                                         if "CUDA" in ln][:1]
    return d


def setup_paths(wt):
    top = Path(wt["worktree"])
    sys.path.insert(0, str(top / "tests" / "contract" / "gpu"))
    sys.path.insert(0, str(top / "tests" / "contract"))


# ------------------------------------------------------------------------------------------------------ day10
def part_day10(wt, run):
    t0 = time.monotonic()
    setup_paths(wt)
    import parcels.gpu.cuda  # noqa: F401  (the NumPy shim, DM7)
    import test_g41_trajectory as T
    import _gpulib as GL
    r = T.gpu_run()
    assert r["device"] == "cuda"
    SCR.mkdir(parents=True, exist_ok=True)
    segs = sorted(r["states"])
    arrays = {"time": np.array(r["times"], np.float64)}
    for c in ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "state"):
        arrays[c] = np.stack([r["states"][s][c] for s in segs])
    np.savez(SCR / f"day10_run{run}.npz", **arrays)
    final = r["states"][segs[-1]]
    np.savez(SCR / f"day10_run{run}_final_state.npz", **final)
    env = gpu_env()
    rec = dict(part=f"day10_run{run}", worktree=wt, device=r["device"], n_segments=len(segs), final_time_s=float(r["times"][-1]),
               loads=list(r["loads"]), gpu_env=env, seconds=round(time.monotonic() - t0, 1), peak_rss_mb=rss())
    save_check(f"day10_run{run}", rec)
    print(f"day10 run{run}: device {r['device']}, {len(segs)} segments, loads {list(r['loads'])}, {rec['seconds']} s, peak RSS {rec['peak_rss_mb']} MB")


# ------------------------------------------------------------------------------------------------------ restart case (i)
def part_restart(wt):
    t0 = time.monotonic()
    top = Path(wt["worktree"])
    driver = top / "tests" / "contract" / "runloop" / "scripts" / "ck13_driver.py"
    out = SCR / "restart_i"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["PARCELS_KELP_DEVICE"] = "cuda"
    plan = [("U", 0, 720, None, None), ("i1", 0, 360, None, "i1_ckpt.npz"), ("i2", 360, 720, "i1_ckpt.npz", None)]
    walls = {}
    for tag, frm, to, cin, cout in plan:
        args = ["--case", "w10k", "--tag", tag, "--out", str(out), "--from-step", str(frm), "--to-step", str(to)]
        if cin:
            args += ["--ckpt-in", str(out / cin)]
        if cout:
            args += ["--ckpt-out", str(out / cout)]
        t1 = time.monotonic()
        p = subprocess.run([str(top / "orchestra" / "bin" / "run"), "python", str(driver), *args], cwd=str(top), env=env, capture_output=True, text=True)
        walls[tag] = round(time.monotonic() - t1, 1)
        if p.returncode != 0:
            print(p.stdout[-1500:], p.stderr[-2500:])
            print(f"driver {tag} failed rc={p.returncode}", file=sys.stderr)
            sys.exit(2)
    setup_paths(wt)
    sys.path.insert(0, str(top / "tests" / "contract" / "runloop"))
    import _rl
    u = _rl.load_dump(out / "U_s720.npz")
    c = _rl.load_dump(out / "i2_s720.npz")
    bad = _rl.dump_differences(u, c)
    members = sorted(k for k in u if k not in ("builds", "pdata_order"))
    import parcels.kelp.io.interfaces as kio
    build = kio.read_checkpoint(out / "i1_ckpt.npz").meta.get("build")
    chk = dict(ok=not bad and u["clock_i8"][0] == 720 and u["soa__particle_id"].size >= 10000 and build is not None and build["device"] == "cuda",
               differing_members=bad, n_members_compared=len(members), step_next=int(u["clock_i8"][0]),
               checkpoint_build=build, i2_equals_U_bit_for_bit=not bad)
    # row groups U vs i2 (t >= tc), as test_case_i_output_rows
    su, gu = _rl.read_groups(out / "U_call0.parquet")
    sb, gb = _rl.read_groups(out / "i2_call0.parquet")
    why = [(_rl.groups_equal(x, y)) for x, y in zip(gu[30:], gb)]
    chk["parquet_rows_t_ge_tc_equal"] = bool(len(gu) == 61 and len(gb) == 31 and all(w is None for w in why))
    chk["ok"] = bool(chk["ok"] and chk["parquet_rows_t_ge_tc_equal"])
    rec = dict(part="restart", worktree=wt, check=chk, driver_walls_s=walls, gpu_env=gpu_env() if False else None,
               seconds=round(time.monotonic() - t0, 1), peak_rss_mb_self=rss())
    save_check("restart", rec)
    print(json.dumps(chk, default=str))
    if not chk["ok"]:
        sys.exit(2)


# ------------------------------------------------------------------------------------------------------ rng
def part_rng(wt):
    t0 = time.monotonic()
    setup_paths(wt)
    import parcels.gpu.cuda  # noqa: F401
    import parcels.gpu.cuda.interfaces as ci
    import _g42lib as L
    keys = np.ascontiguousarray(L.fr("keys"))
    h = ci.rng_hash(keys)
    u1, u2 = ci.rng_uniforms(h)
    g1, g2 = ci.rng_normals(h)
    out = SCR / "rng"
    out.mkdir(parents=True, exist_ok=True)
    chk = {}
    for name, a in (("h", h), ("u1", u1), ("u2", u2)):
        ref = L.fr(name)
        chk[f"{name}_dtype_shape"] = bool(a.dtype == ref.dtype and a.shape == ref.shape)
        chk[f"{name}_differing_vs_F_R"] = int((L.col_bits(a) != L.col_bits(ref)).sum())
    for name, a in (("g1", g1), ("g2", g2)):
        ref = L.fr(name)
        diff = np.abs(a - ref)
        zero = ref == 0.0
        rel = np.where(zero, 0.0, diff / np.where(zero, 1.0, np.abs(ref)))
        chk[f"{name}_bit_identical"] = int((L.col_bits(a) == L.col_bits(ref)).sum())
        chk[f"{name}_max_rel_diff_vs_F_R"] = float(rel.max())
        chk[f"{name}_finite"] = bool(np.isfinite(a).all())
    chk["u_in_open_unit_interval"] = bool((u1 > 0).all() and (u1 < 1).all() and (u2 > 0).all() and (u2 < 1).all())
    chk["n_keys"] = int(keys.shape[0])
    chk["ok"] = bool(all(chk[f"{n}_differing_vs_F_R"] == 0 and chk[f"{n}_dtype_shape"] for n in ("h", "u1", "u2")) and chk["u_in_open_unit_interval"]
                     and chk["g1_finite"] and chk["g2_finite"])
    for name, a in (("keys", keys), ("h", h), ("u1", u1), ("u2", u2), ("g1", g1), ("g2", g2)):
        if name != "keys":
            np.save(out / f"{name}.npy", a)
    env = gpu_env()
    rec = dict(part="rng", worktree=wt, check=chk, gpu_env=env, seconds=round(time.monotonic() - t0, 1), peak_rss_mb=rss())
    save_check("rng", rec)
    print(json.dumps(chk))
    if not chk["ok"]:
        sys.exit(2)


# ------------------------------------------------------------------------------------------------------ finalize
def finalize():
    setup_paths_main = None  # noqa: F841
    allchk = {p.stem: json.load(open(p)) for p in sorted(CHK.glob("*.json"))}
    need = {"day10_run1", "day10_run2", "restart", "rng"}
    assert need <= set(allchk), f"missing check records {need - set(allchk)}"
    r1 = dict(np.load(SCR / "day10_run1.npz"))
    r2 = dict(np.load(SCR / "day10_run2.npz"))
    # self-check (a): run2 == run1 per particle_id, bit for bit, every segment, every column
    bad = []
    for c in r1:
        if r1[c].dtype != r2[c].dtype or r1[c].shape != r2[c].shape or r1[c].tobytes() != r2[c].tobytes():
            bad.append(c)
    sc = {"day10_second_run_equals_first_bitwise": dict(ok=not bad, differing_columns=bad, n_columns=len(r1))}
    # self-check (b): day10 vs F-C within P4.G4.1 day10 (the test's own helpers' formulas, restated: separation per tests/contract/p2lib.separation)
    ref = dict(np.load(G / "p4" / "cpu_ref" / "traj" / "w10_10k.npz"))
    import yaml
    tol = yaml.load((MAIN / "orchestra" / "contracts" / "tolerances.yaml").read_text(), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    thr = tol["P4"]["G4.1"]["day10"]["thresholds"]
    kc = np.load(G / "p1" / "kelp_reader" / "static.npz", allow_pickle=False)
    info = json.loads(str(kc["info"]))
    M, D2R = float(info["METERS_PER_DEG_LAT"]), float(info["DEG2RAD"])
    sets = np.array([ln.split(",")[1] for ln in open(G / "p0" / "kelp" / "w10_10k" / "release_set.csv").read().splitlines()[1:]]) \
        if False else None
    import csv
    with open(G / "p0" / "kelp" / "w10_10k" / "release_set.csv", newline="") as f:
        sets = np.array([row["set"] for row in csv.DictReader(f)])
    main = sets == "main"
    fails, codebad, rep = [], {}, {}
    for k in range(60):
        t = float(r1["time"][k])
        kk = int(np.nonzero(ref["time"] == t)[0][0])
        ids = ref["particle_id"][kk]
        assert np.array_equal(r1["particle_id"][k], ids)
        la, lb = r1["lat"][k], ref["lat"][kk]
        dx = (r1["lon"][k] - ref["lon"][kk]) * M * np.cos(lb * D2R)
        dy = (la - lb) * M
        h = np.hypot(dx, dy)
        v = np.abs(r1["z"][k] - ref["z"][kk])
        cb = (r1["kelp_status"][k] != ref["kelp_status"][kk]) | (r1["failure_reason"][k] != ref["failure_reason"][kk])
        if cb.any():
            codebad[int(t)] = int(cb.sum())
        st = {}
        for q, arr in (("h", h[main]), ("v", v[main])):
            st[q] = dict(median=float(np.median(arr)), p95=float(np.percentile(arr, 95)), max=float(arr.max()))
        rep[int(t)] = st
    s10 = rep[864000]
    for q, key in (("h", "horizontal_m"), ("v", "vertical_m")):
        for stat in ("median", "p95", "max"):
            if not s10[q][stat] <= thr[key][stat]:
                fails.append(f"day10 {q} {stat} {s10[q][stat]:.6g} > {thr[key][stat]}")
    sc["day10_vs_F_C_within_P4_G4_1_day10"] = dict(ok=not fails and not codebad, failures=fails, code_mismatch_by_time=codebad, thresholds=thr,
                                                   day10=s10, day1=rep[86400], all_times=rep,
                                                   separation_formula="h = hypot((lon_a - lon_b) * M * cos(lat_b * D2R), (lat_a - lat_b) * M), v = |z_a - z_b|; M, D2R from the P1 kelp_reader fixture info (v1.4 K3)")
    sc["restart_case_i"] = allchk["restart"]["check"]
    sc["rng_vs_F_R"] = allchk["rng"]["check"]
    for n in ("day10_run1", "day10_run2"):
        sc[f"{n}_run"] = dict(ok=allchk[n]["device"] == "cuda" and allchk[n]["n_segments"] == 60, device=allchk[n]["device"], loads=allchk[n]["loads"])
    ok = all(v["ok"] for v in sc.values())
    OUT.mkdir(parents=True, exist_ok=True)
    if ok:
        shutil.copy(SCR / "day10_run1.npz", OUT / "day10_w10_10k.npz")
        shutil.copy(SCR / "day10_run1_final_state.npz", OUT / "day10_final_kelp_state.npz")
        (OUT / "restart_i").mkdir(exist_ok=True)
        for f in ("i2_s720.npz", "U_s720.npz", "i2_call0.parquet", "U_call0.parquet", "i1_ckpt.npz"):
            shutil.copy(SCR / "restart_i" / f, OUT / "restart_i" / f)
        (OUT / "rng").mkdir(exist_ok=True)
        for f in ("h", "u1", "u2", "g1", "g2"):
            shutil.copy(SCR / "rng" / f"{f}.npy", OUT / "rng" / f"{f}.npy")
    files = {str(p.relative_to(OUT)): dict(bytes=p.stat().st_size, sha256=sha(p)) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "PROVENANCE.json"}
    inputs = [dict(path=str(p), sha256=sha(p)) for p in [G / "p0" / "kelp" / "w10_10k" / "release_set.txt", G / "p0" / "kelp" / "w10_10k" / "release_set.csv",
                                                       G / "p4" / "cpu_ref" / "traj" / "w10_10k.npz", *sorted((G / "p4" / "kelp_rng").glob("*.npy")),
                                                       G / "p4" / "kelp_rng" / "PROVENANCE.json",
                                                       HOME / "data" / "derived" / "p0" / "mesh" / "PSY4V3R1_peru_mesh_mask.nc",
                                                       *sorted((HOME / "data" / "derived" / "p0" / "forcing" / "w10").glob("*.nc"))]]
    wt = allchk["rng"]["worktree"]
    prov = dict(
        task="P5-O1 F-G gpu_ref", contract="MERGE_SPEC v1.78 F-G; v1.58 CR1-CR8; v1.59 RR1-RR4; I9-1",
        created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        code=dict(reference="fork GPU build at tag gate-P4 in a detached worktree (parcels imported from its src/, asserted); built before any Phase 5 code",
                  tag="gate-P4", commit=wt["head"], worktree=wt["worktree"], parcels_version=wt["parcels_version"]),
        gpu_environment=allchk["rng"]["gpu_env"], gpu_environment_day10_run1=allchk["day10_run1"]["gpu_env"],
        script=str(SELF), script_sha256=sha(SELF), repo_git_head=git("rev-parse", "HEAD", cwd=str(MAIN)),
        git_status_of_scripts=git("status", "--short", "--", "oracle/p5_gpu_ref.py", cwd=str(MAIN)) or "clean (tracked, unmodified)",
        commands=["cd /home/danliba/bench-runs/p5o1/wt-gate-P4; python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q "
                  "-p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_gpu_ref.py "
                  "--part <day10 --run 1 | day10 --run 2 | restart | rng>; then --part finalize (default env, no GPU)"],
        run_config=dict(day10="test_g41_trajectory.gpu_run(): W10 forcing, p0 golden 10k release set, PARCELS_KELP_DEVICE = cuda, parity config (continuity + residual), "
                              "dt 1200 s, 60 segments of 14400 s, no PARCELS_KELP_CAPACITY (default GPU plan); states by particle_id after each segment",
                        restart_case_i="tests/contract/runloop/scripts/ck13_driver.py --case w10k: U 0 -> 720, i1 0 -> 360 + checkpoint, i2 360 -> 720 resumed, "
                                       "separate processes, PARCELS_KELP_DEVICE = cuda; outputdt 14400 s",
                        rng="ci.rng_hash / rng_uniforms / rng_normals of F-R keys (10^6 x 5 uint64)",
                        seeds="none in the runs (RNG is counter-based; F-R keys carry the seeds); release set = frozen p0 file"),
        runs={k: dict(seconds=v.get("seconds"), peak_rss_mb=v.get("peak_rss_mb", v.get("peak_rss_mb_self")), driver_walls_s=v.get("driver_walls_s"))
              for k, v in allchk.items()},
        inputs=inputs, files=files, self_checks=sc, self_checks_all_ok=ok,
        output_layout=dict(day10_w10_10k_npz="time (60,) float64; particle_id int64, lon, lat, z float64, kelp_status, failure_reason int8, state: (60, 10000) by "
                                             "ascending particle_id after each 14400 s segment (the frozen test's host states)",
                           day10_final_kelp_state_npz="the same columns at t = 864000 s, 1-D by particle_id",
                           restart_i="i2_s720.npz / U_s720.npz = _rl.state_dump at step 720 (the CK13 comparison arrays); Parquet files of the calls; i1_ckpt.npz the step-360 checkpoint",
                           rng="GPU h (uint64), u1, u2, g1, g2 (float64) of F-R's keys, same order"),
        env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__))
    with open(OUT / "PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    print("PROVENANCE.json written; all self-checks ok:", ok, "; files:", len(files))
    print(json.dumps({k: v["ok"] for k, v in sc.items()}))
    if not ok:
        sys.exit(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True, choices=["day10", "restart", "rng", "finalize"])
    ap.add_argument("--run", type=int, default=1)
    a = ap.parse_args()
    if a.part == "finalize":
        return finalize()
    wt = wt_info()
    if a.part == "day10":
        part_day10(wt, a.run)
    elif a.part == "restart":
        part_restart(wt)
    else:
        part_rng(wt)


if __name__ == "__main__":
    main()
