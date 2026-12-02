"""P5-O1 fixture F-W ~/data/golden/p5/cpu_wrap/ (MERGE_SPEC v1.78 F-W; v1.69 FW1-FW7, v1.70 RW1-RW4). Default env, fork CPU build of a
DETACHED WORKTREE at tag gate-P4 (parcels imported from the worktree's src/, asserted). One heavy part per process, under the exclusive
machine lock and the D-107 memory cap:

    cd /home/danliba/bench-runs/p5o1/wt-gate-P4
    python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user --scope -q \
        -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_cpu_wrap.py --part <selfcheck|cycle|backward>
    ... orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_cpu_wrap.py --part finalize

selfcheck : the F-C part-1 per_step (reusing oracle/p4_cpu_reference.py's functions) built at gate-P4 == ~/data/golden/p4/cpu_ref/per_step (built
            at gate-P3) bitwise, every array of the 11 files.
cycle     : the p0 golden 10k release set released at t = 2,419,200 s (day 28), on_exhausted = "cycle", M31 forcing, dt 1200 s, runtime
            518,400 s (to t = 2,937,600 s, 432 steps), outputs every 14,400 s (Parquet) + kelp_state at the end; continuity + residual;
            continuity / residual check of the output; the record build order (run.build_counts insertion order, as F-C records/order.json).
backward  : the same set released at t = 1,036,800 s (day 12), on_exhausted = "stop", dt = -1200 s, runtime 345,600 s (to day 8); same outputs.
finalize  : PROVENANCE.json from the check records (numpy only).
"""
import argparse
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p4_cpu_reference as P4  # noqa: E402  (functions only; its main() is not run)

HOME = Path("/home/danliba")
MAIN = HOME / "parcels-gpu"
G = HOME / "data" / "golden"
DER = HOME / "data" / "derived" / "p0"
OUT = G / "p5" / "cpu_wrap"
SCR = HOME / "oracle-scratch" / "p5" / "cpu_wrap"
CHK = SCR / "checks"
SELF = Path(os.path.abspath(__file__))
M31 = {k: DER / "forcing" / "m31" / f"PSY4V3R1_peru_1d_20131001_20131031_grid_{k}.nc" for k in "TUVW"}
MESH = P4.MESH
DT, DAY, SEG, N = 1200.0, 86400.0, 14400.0, 10000
T_CYCLE0, CYCLE_RUNTIME = 28 * DAY, 6 * DAY          # 2,419,200 s -> 2,937,600 s
T_BACK0, BACK_RUNTIME = 12 * DAY, 4 * DAY            # day 12 -> day 8
TAG_WANT = "gate-P4"


def wt_info():
    top = P4.git("rev-parse", "--show-toplevel", cwd=os.getcwd())
    import parcels
    pf = os.path.realpath(parcels.__file__)
    if not pf.startswith(os.path.realpath(top) + os.sep + "src" + os.sep):
        raise SystemExit(f"parcels.__file__ = {pf} is not under {top}/src")
    head = P4.git("rev-parse", "HEAD", cwd=top)
    tags = P4.git("tag", "--points-at", "HEAD", cwd=top).split()
    if TAG_WANT not in tags:
        raise SystemExit(f"worktree HEAD {head} is not tagged {TAG_WANT}: {tags}")
    dirty = P4.git("status", "--porcelain", "--untracked-files=no", "--", "src", cwd=top)
    if dirty:
        raise SystemExit(f"worktree src/ is dirty: {dirty[:200]}")
    return dict(worktree=top, head=head, tags=tags, parcels_file=pf, parcels_version=parcels.__version__)


def save_check(name, d):
    CHK.mkdir(parents=True, exist_ok=True)
    with open(CHK / f"{name}.json", "w") as f:
        json.dump(d, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def make_fieldset_m31():
    import parcels
    import xarray as xr

    def load(kind, var):
        return xr.open_dataset(M31[kind])[var].fillna(0.0)

    coords = xr.open_dataset(MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def part_selfcheck(wt):
    t0 = time.time()
    m = P4.get_mesh()
    smesh = P4.build_step_mesh(m)
    recs = P4.Records(m)
    res = P4.per_step_all(recs, smesh)
    diffs, n = [], 0
    for h in P4.HOURS:
        ref = np.load(G / "p4" / "cpu_ref" / "per_step" / f"h{h:03d}.npz")
        assert sorted(ref.files) == sorted(res[h]), (h, ref.files, sorted(res[h]))
        for k in ref.files:
            n += 1
            if not P4.same(ref[k], res[h][k]):
                diffs.append(f"h{h:03d}.{k}")
    chk = dict(ok=not diffs, n_arrays_compared=n, differing=diffs[:20], files=len(P4.HOURS),
               reference="~/data/golden/p4/cpu_ref/per_step (built at gate-P3)")
    rec = dict(part="selfcheck", worktree=wt, check=chk, seconds=round(time.time() - t0, 1),
               peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1))
    save_check("selfcheck", rec)
    print(json.dumps(chk))
    if diffs:
        sys.exit(2)


def run_case(name, wt, t_start, dt, runtime, on_exhausted):
    import parcels
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri
    from parcels.kelp.io import _io
    t0 = time.monotonic()
    rel = P4.release_set()
    fs = make_fieldset_m31()
    scratch = Path(tempfile.mkdtemp(prefix=f"p5o1_{name}_", dir=str(HOME / "oracle-scratch" / "p5")))
    cfg = P4.write_cfg(scratch / "run.toml", on_exhausted=on_exhausted)
    outd = SCR / name
    outd.mkdir(parents=True, exist_ok=True)
    pset = parcels.ParticleSet(fieldset=fs, x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy(),
                               t=np.full(N, t_start).astype(np.int64).astype("timedelta64[s]"))
    pq = outd / "traj.parquet"
    if pq.exists():
        pq.unlink()
    with P4.env(cfg):
        pf = parcels.ParticleFile(pq, outputdt=SEG, mode="w")
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=dt, runtime=runtime, output_file=pf, verbose_progress=False)
        soa = ri.kelp_state(pset)
        o = np.argsort(soa.particle_id)
        final = dict(particle_id=np.array(soa.particle_id[o], np.int64), lon=np.array(soa.lon[o]), lat=np.array(soa.lat[o]),
                     z=np.array(soa.z[o]), kelp_status=np.array(soa.kelp_status[o]), failure_reason=np.array(soa.failure_reason[o]),
                     state=np.array(soa.state[o]))
        clock = kio.kelp_run_clock(pset)
        run = _io._run_of(pset)
        order = [int(k) for k in run.build_counts]
        builds_sorted = {str(k): int(v) for k, v in _io.kelp_record_builds(pset).items()}
        builds_counts = {str(k): int(v) for k, v in run.build_counts.items()}
    np.savez(outd / "final_state.npz", **final)
    import pyarrow.parquet as papq
    tab = papq.ParquetFile(str(pq)).read()
    times = np.unique(tab.column("t").to_numpy())
    steps_expected = int(round(abs(runtime) / abs(dt)))
    checks = {}
    checks["t_run_start_equals_release"] = dict(ok=bool(clock.t_run_start == t_start), t_run_start=float(clock.t_run_start), want=t_start)
    checks["steps_and_clock"] = dict(ok=bool(clock.step_next == steps_expected and clock.dt == dt and clock.t == t_start + dt * steps_expected),
                                     step_next=int(clock.step_next), t=float(clock.t), dt=float(clock.dt), want_steps=steps_expected)
    checks["final_state_counts_dtypes"] = dict(ok=bool(len(final["lon"]) == N and final["lon"].dtype == np.float64 and final["kelp_status"].dtype == np.int8
                                                       and np.isfinite(final["lon"][final["kelp_status"] == 1]).all()),
                                               n_alive=int((final["kelp_status"] == 1).sum()),
                                               status_counts={int(k): int((final["kelp_status"] == k).sum()) for k in np.unique(final["kelp_status"])})
    checks["parquet_rows"] = dict(ok=bool(tab.num_rows > 0), n_rows=int(tab.num_rows), columns=tab.column_names, n_times=int(times.size),
                                  t_first=float(times[0]), t_last=float(times[-1]))
    if name == "cycle_day28_to_34":
        want = [28, 29, 30, 0, 1, 2, 3, 4]
        # the build order is the CPU's (RT3 may add one next record); the lookahead is part of it as recorded
        checks["record_build_order"] = dict(ok=bool(order[:8] == want[:len(order[:8])] or order[:7] == want[:7]), order=order, expected_prefix_FW5=want,
                                            builds_per_record=builds_counts)
    else:
        checks["record_build_order"] = dict(ok=bool(len(order) > 0 and len(set(order)) == len(order)), order=order, builds_per_record=builds_counts)
    checks["sorted_accessor_equals_sorted_order"] = dict(ok=bool(sorted(order) == [int(k) for k in builds_sorted]))
    bad = [k for k, v in checks.items() if not v["ok"]]
    out = dict(case=name, on_exhausted=on_exhausted, t_start_s=t_start, dt_s=dt, runtime_s=runtime, n_particles=N, records_in_build_order=order,
               builds_per_record=builds_counts, kelp_record_builds_sorted=builds_sorted, steps=steps_expected,
               parquet_times_s=times.tolist(),
               note="records_in_build_order = dict insertion order of the run's build_counts (the order the CPU run path builds records, RT3 / RW1)")
    with open(outd / "records_order.json", "w") as f:
        json.dump(out, f, indent=1)
    rec = dict(part=name, worktree=wt, checks=checks, seconds=round(time.monotonic() - t0, 1),
               peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1))
    save_check(name, rec)
    shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps({k: (v["ok"], {kk: vv for kk, vv in v.items() if kk in ("order", "n_rows", "step_next", "n_alive", "status_counts")}) for k, v in checks.items()}))
    print(f"{name}: {rec['seconds']} s, peak RSS {rec['peak_rss_mb']} MB")
    if bad:
        print("SELF-CHECK FAILED", bad, file=sys.stderr)
        sys.exit(2)


def finalize():
    allchk = {p.stem: json.load(open(p)) for p in sorted(CHK.glob("*.json"))}
    need = {"selfcheck", "cycle_day28_to_34", "backward_day12_to_8"}
    assert need <= set(allchk), f"missing check records: {need - set(allchk)}"
    OUT.mkdir(parents=True, exist_ok=True)
    for case in ("cycle_day28_to_34", "backward_day12_to_8"):
        d = OUT / case
        d.mkdir(parents=True, exist_ok=True)
        for f in ("traj.parquet", "final_state.npz", "records_order.json"):
            shutil.copy(SCR / case / f, d / f)
    files = {str(p.relative_to(OUT)): dict(bytes=p.stat().st_size, sha256=P4.sha(p)) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "PROVENANCE.json"}
    inputs = [dict(path=str(p), sha256=P4.sha(p)) for p in [MESH, *M31.values(), DER / "MANIFEST.sha256", DER / "PROVENANCE.json",
                                                              G / "p0" / "kelp" / "w10_10k" / "release_set.txt", G / "p0" / "kelp" / "w10_10k" / "release_set.csv"]]
    inputs += [dict(path=str(p), sha256=P4.sha(p)) for p in sorted((G / "p4" / "cpu_ref" / "per_step").glob("*.npz"))]
    import numba, pandas, pyarrow, xarray
    ok = all(v["ok"] for r in allchk.values() for v in ([r["check"]] if "check" in r else r["checks"].values()))
    wt = allchk["selfcheck"]["worktree"]
    prov = dict(
        task="P5-O1 F-W cpu_wrap", contract="MERGE_SPEC v1.78 F-W; v1.69 FW1-FW7; v1.70 RW1-RW4",
        created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        code=dict(reference="fork CPU build at tag gate-P4 in a detached worktree (parcels imported from its src/, asserted)", tag="gate-P4",
                  commit=wt["head"], worktree=wt["worktree"], parcels_version=wt["parcels_version"]),
        script=str(SELF), script_sha256=P4.sha(SELF),
        producing_scripts=[dict(path=str(p), sha256=P4.sha(p)) for p in (SELF, MAIN / "oracle" / "p4_cpu_reference.py")],
        repo_git_head=P4.git("rev-parse", "HEAD", cwd=str(MAIN)),
        git_status_of_scripts=P4.git("status", "--short", "--", "oracle/p5_cpu_wrap.py", cwd=str(MAIN)) or "clean (tracked, unmodified)",
        commands=["cd /home/danliba/bench-runs/p5o1/wt-gate-P4; python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run "
                  "--user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_cpu_wrap.py "
                  "--part <selfcheck|cycle|backward>; then --part finalize"],
        run_config=dict(dt_s=DT, output_interval_s=SEG, w_source="continuity", w_surface="residual",
                        release_set="p0 KELP golden release_set.txt (10000 = 9000 main at 300 m, 500 edge_surface, 500 edge_bottom)",
                        cycle=dict(on_exhausted="cycle", t_start_s=T_CYCLE0, runtime_s=CYCLE_RUNTIME, t_end_s=T_CYCLE0 + CYCLE_RUNTIME, forcing="m31 (31 records)"),
                        backward=dict(on_exhausted="stop", t_start_s=T_BACK0, dt_s=-DT, runtime_s=BACK_RUNTIME, forcing="m31 (31 records)"),
                        seeds="none (no random draws; release set is the frozen p0 file)",
                        release_time="all particles t = t_start (timedelta64[s]); particle_id = file order",
                        outputs="traj.parquet = ParticleFile(outputdt = 14400 s, mode w) rows by (t, particle_id); final_state.npz = kelp_state by ascending "
                                "particle_id (particle_id, lon, lat, z float64; kelp_status, failure_reason int8; state)"),
        runs={k: dict(seconds=v.get("seconds"), peak_rss_mb=v.get("peak_rss_mb")) for k, v in allchk.items()},
        inputs=inputs, files=files, self_checks={k: (v.get("check") or v.get("checks")) for k, v in allchk.items()}, self_checks_all_ok=ok,
        env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, numba=numba.__version__, pandas=pandas.__version__,
                 pyarrow=pyarrow.__version__, xarray=xarray.__version__, env="orchestra/bin/run (.pixi/envs/default), fork src/ from the worktree"))
    with open(OUT / "PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    print("PROVENANCE.json written; all self-checks ok:", ok, "; files:", len(files))
    if not ok:
        sys.exit(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True, choices=["selfcheck", "cycle", "backward", "finalize"])
    a = ap.parse_args()
    if a.part == "finalize":
        return finalize()
    wt = wt_info()
    if a.part == "selfcheck":
        part_selfcheck(wt)
    elif a.part == "cycle":
        run_case("cycle_day28_to_34", wt, T_CYCLE0, DT, CYCLE_RUNTIME, "cycle")
    else:
        run_case("backward_day12_to_8", wt, T_BACK0, -DT, BACK_RUNTIME, "stop")


if __name__ == "__main__":
    main()
