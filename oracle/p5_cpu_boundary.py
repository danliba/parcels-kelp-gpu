"""P5-O1b fixture F-B ~/data/golden/p5/cpu_boundary/ (MERGE_SPEC v1.78 F-B row and "F-B layout"; v1.68 BC4, BC5, BC9, BC11; v1.75 GB8).
FORK-BUILT parity reference (written exception, brief P5-O1b Addendum 1): the sampler, the CPU run and the BC9 counts all use the fork's
convert_mesh, shared with the GPU build that G5.7 compares (common-mode risk, recorded in PROVENANCE.md). Parts, one per process:

  release  (cwd = main checkout, orchestra/bin/run): draw_case2_starts("c", 100000, seed=20131001) twice, release file (release_t all 0.0), sha256s.
  run      (cwd = worktree gate-P4, orchestra/bin/run, exclusive machine lock + memory cap): the CPU run, traj.parquet, final_state.npz, BC9 counts.
  finalize (cwd = main checkout, orchestra/bin/run; imports numba/pandas/pyarrow/xarray): self-checks, copy to ~/data/golden/p5/cpu_boundary/, PROVENANCE.json.

    python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user --scope -q \
        -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_cpu_boundary.py --part run
"""
import argparse
import json
import os
import platform
import resource
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p5_cpu_wrap as W  # noqa: E402  (helpers only; its main() is not run)

P4 = W.P4
HOME, MAIN, G = W.HOME, W.MAIN, W.G
OUT = G / "p5" / "cpu_boundary"
SCR = HOME / "oracle-scratch" / "p5o1b"
CHK = SCR / "checks"
SELF = Path(os.path.abspath(__file__))
REL_NAME = "release_layout_c_100000.npz"
N, SEED, DT, SEG, RUNTIME = 100000, 20131001, 1200.0, 14400.0, 864000.0
ALIVE, OUTSIDE = 1, 3


def save_check(name, d):
    CHK.mkdir(parents=True, exist_ok=True)
    with open(CHK / f"{name}.json", "w") as f:
        json.dump(d, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def part_release():
    sys.path.insert(0, str(MAIN / "bench"))
    import release_case2 as R
    import parcels
    t0 = time.monotonic()
    top = P4.git("rev-parse", "--show-toplevel", cwd=os.getcwd())
    assert os.path.realpath(top) == str(MAIN), top
    pf = os.path.realpath(parcels.__file__)
    assert pf.startswith(str(MAIN) + os.sep + "src" + os.sep), pf
    SCR.mkdir(parents=True, exist_ok=True)
    s1 = R.draw_case2_starts("c", N, SEED)
    s1["release_t"] = np.zeros(N)                       # F-B layout: all released at t = 0.0
    sha1 = R.write_release_file(s1, SCR / REL_NAME)
    s2 = R.draw_case2_starts("c", N, SEED)
    s2["release_t"] = np.zeros(N)
    sha2 = R.write_release_file(s2, SCR / "second_draw" / REL_NAME)
    rel_path = "bench/release_case2.py"
    rec = dict(part="release", sha256=sha1, second_draw_sha256=sha2, identical=bool(sha1 == sha2), n_eligible=s1["n_eligible"],
               mesh_sha256=s1["mesh_sha256"], sampler_commit=P4.git("log", "-1", "--format=%H", "--", rel_path, cwd=str(MAIN)),
               sampler_sha256=P4.sha(MAIN / rel_path), sampler_git_status=P4.git("status", "--short", "--", rel_path, cwd=str(MAIN)) or "clean",
               main_head=P4.git("rev-parse", "HEAD", cwd=str(MAIN)), parcels_file=pf, seconds=round(time.monotonic() - t0, 1))
    save_check("release", rec)
    print(json.dumps(rec))
    if sha1 != sha2:
        sys.exit(2)


# ---------------------------------------------------------------- BC9 by GB8's NEMO rules with gate-P4's bound functions
class Lookup:
    def __init__(self):
        import parcels.gpu.step.interfaces as si
        from parcels.kelp import interfaces as ki
        self.si = si
        self.cm = ki.convert_mesh(P4.MESH)
        self.sm = si.build_step_mesh(self.cm)
        self.nlev = np.asarray(self.cm.nlev)
        self.zw = np.asarray(self.cm.zw, np.float64)
        self.e3b = np.asarray(self.cm.e3b, np.float64)
        self.ny = self.nlev.shape[0]

    def __call__(self, lon, lat, z):
        lon, lat, z = (np.ascontiguousarray(a, np.float64) for a in (lon, lat, z))
        elem = np.asarray(self.si.find_elements(self.sm, lon, lat), np.int64)
        has = elem >= 0
        n_wet = int(self.sm.n_wet)
        dry_ring = elem >= n_wet
        j = np.full(elem.shape, -1, np.int64)
        i = np.full(elem.shape, -1, np.int64)
        ji = np.asarray(self.sm.elem_ji)
        j[has], i[has] = ji[elem[has], 0], ji[elem[has], 1]
        nl = np.zeros(elem.shape, np.int64)
        inr = has & (j < self.nlev.shape[0]) & (i < self.nlev.shape[1])
        nl[inr] = self.nlev[j[inr], i[inr]]
        k = np.full(elem.shape, -1, np.int64)
        ok = has & (nl >= 1) & np.isfinite(z)
        kk = np.minimum(nl - 1, np.maximum(0, np.searchsorted(self.zw, np.where(ok, z, 0.0), side="right") - 1))
        k[ok] = kk[ok]
        pb = np.zeros(elem.shape, bool)
        m = k >= 0
        km = k[m]
        pb[m] = (km == nl[m] - 1) & (self.e3b[j[m], i[m]] < (self.zw[km + 1] - self.zw[km]) * (1.0 - 1e-4))
        return dict(elem=elem, dry_ring=dry_ring, j=j, i=i, k=k, partial_bottom=pb)


def bc9_counts(lk, final, tab):
    E = lk(final["lon"], final["lat"], final["z"])
    st, fr = final["kelp_status"], final["failure_reason"]
    pairs = {}
    for a, b in zip(st.tolist(), fr.tolist()):
        pairs[f"{a}/{b}"] = pairs.get(f"{a}/{b}", 0) + 1
    outside = st == OUTSIDE
    south = outside & (E["j"] == 1)
    north = outside & ~south & (E["j"] == lk.ny - 1)
    west = outside & ~south & ~north & (E["i"] == 1)
    other = outside & ~south & ~north & ~west
    x, y, z = (tab.column(c).to_numpy().astype(np.float64) for c in ("x", "y", "z"))
    pid = tab.column("particle_id").to_numpy()
    Er = lk(x, y, z)
    entered = np.zeros(N, bool)
    entered[pid[Er["partial_bottom"]]] = True
    return dict(
        method=("v1.68 BC9 with v1.75 GB8's NEMO rules evaluated from gate-P4's own bound functions (no kelp_element_lookup exists at gate-P4): "
                "parcels.kelp.interfaces.convert_mesh(Peru mesh) as the run used it, parcels.gpu.step.interfaces.build_step_mesh and find_elements, "
                "the ConvertedMesh's nlev, zw, e3b. land = ALIVE and elem >= n_wet; open_edge_exit = OUTSIDE with element j == 1 (south), j == ny-1 "
                "(north), i == 1 (west), each counted once in that order; outside_other = OUTSIDE and not open-edge; partial_bottom = k == nlev-1 and "
                "e3b < (zw[k+1]-zw[k])*(1-1e-4); final_state.npz float64 positions for code_pairs, land, open_edge_exit, outside_other, "
                "partial_bottom_at_t; partial_bottom_entries = distinct particles with partial_bottom at any traj.parquet row (61 output times, float32 "
                "x, y, z widened to float64)."),
        t_s=RUNTIME, code_pairs=pairs, land=int(((st == ALIVE) & E["dry_ring"]).sum()),
        open_edge_exit=dict(south=int(south.sum()), north=int(north.sum()), west=int(west.sum())), outside_other=int(other.sum()),
        partial_bottom_at_t=int(E["partial_bottom"].sum()), partial_bottom_entries=int(entered.sum()))


def part_run():
    import parcels
    import parcels.kelp.run.interfaces as ri
    import pyarrow.parquet as papq
    wt = W.wt_info()
    t0 = time.monotonic()
    with np.load(SCR / REL_NAME) as d:
        lon, lat, z, rt = d["lon"].copy(), d["lat"].copy(), d["z"].copy(), d["release_t"].copy()
    assert len(lon) == N and not rt.any()
    fs = W.make_fieldset_m31()
    scratch = Path(tempfile.mkdtemp(prefix="p5o1b_", dir=str(SCR)))
    cfg = P4.write_cfg(scratch / "run.toml", on_exhausted="stop")
    pq = SCR / "traj.parquet"
    if pq.exists():
        pq.unlink()
    pset = parcels.ParticleSet(fieldset=fs, x=lon, y=lat, z=z, t=np.zeros(N).astype(np.int64).astype("timedelta64[s]"))
    with P4.env(cfg):
        pf = parcels.ParticleFile(pq, outputdt=SEG, mode="w")
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=RUNTIME, output_file=pf, verbose_progress=False)
        soa = ri.kelp_state(pset)
        o = np.argsort(soa.particle_id)
        final = dict(particle_id=np.array(soa.particle_id[o], np.int64), lon=np.array(soa.lon[o]), lat=np.array(soa.lat[o]),
                     z=np.array(soa.z[o]), kelp_status=np.array(soa.kelp_status[o]), failure_reason=np.array(soa.failure_reason[o]),
                     state=np.array(soa.state[o]))
    np.savez(SCR / "final_state.npz", **final)
    t_run = round(time.monotonic() - t0, 1)
    tab = papq.ParquetFile(str(pq)).read()
    counts = bc9_counts(Lookup(), final, tab)
    rec = dict(part="run", worktree=wt, seconds_run=t_run, seconds=round(time.monotonic() - t0, 1), bc9_counts=counts, n_rows=int(tab.num_rows),
               peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1))
    save_check("run", rec)
    shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps(counts))
    print(f"run: {rec['seconds']} s (run {t_run} s), peak RSS {rec['peak_rss_mb']} MB")


def finalize():
    import pyarrow.parquet as papq
    rel, run = (json.load(open(CHK / f"{n}.json")) for n in ("release", "run"))
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (REL_NAME, "traj.parquet", "final_state.npz"):
        shutil.copy(SCR / f, OUT / f)
    counts = run["bc9_counts"]
    with np.load(OUT / "final_state.npz") as d:
        fs = {k: d[k] for k in d.files}
    times = np.unique(papq.ParquetFile(str(OUT / "traj.parquet")).read().column("t").to_numpy())
    pairs = counts["code_pairs"]
    out_pairs = sum(v for k, v in pairs.items() if k.split("/")[0] == str(OUTSIDE))
    sc = {
        "code_pairs_sum_100000": dict(ok=sum(pairs.values()) == N, sum=sum(pairs.values())),
        "outside_pairs_equal_open_edge_plus_other": dict(ok=out_pairs == sum(counts["open_edge_exit"].values()) + counts["outside_other"], outside_pairs=out_pairs,
                                                         open_edge=sum(counts["open_edge_exit"].values()), outside_other=counts["outside_other"]),
        "traj_61_output_times_0_to_864000": dict(ok=bool(times.size == 61 and np.array_equal(times, np.arange(61) * SEG)), n_times=int(times.size),
                                                 t_first=float(times[0]), t_last=float(times[-1])),
        "release_sha256_equals_release_file_sha256": dict(ok=P4.sha(OUT / REL_NAME) == rel["sha256"], sha256=rel["sha256"]),
        "final_state_particle_id_0_to_99999_ascending": dict(ok=bool(np.array_equal(fs["particle_id"], np.arange(N)))),
        "second_draw_identical_sha256": dict(ok=rel["identical"], first=rel["sha256"], second=rel["second_draw_sha256"]),
        "final_state_keys_dtypes": dict(ok=bool(sorted(fs) == sorted(["particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "state"])
                                                and fs["lon"].dtype == np.float64 and fs["kelp_status"].dtype == np.int8),
                                        dtypes={k: str(v.dtype) for k, v in fs.items()}),
    }
    ok = all(v["ok"] for v in sc.values())
    wt = run["worktree"]
    files = {p.name: dict(bytes=p.stat().st_size, sha256=P4.sha(p)) for p in (OUT / REL_NAME, OUT / "traj.parquet", OUT / "final_state.npz")}
    inputs = [dict(path=str(p), sha256=P4.sha(p)) for p in [W.MESH, *[W.M31[k] for k in "TUVW"], W.DER / "MANIFEST.sha256", W.DER / "PROVENANCE.json"]]
    import numba, pandas, pyarrow, xarray
    prov = dict(
        task="P5-O1b F-B cpu_boundary", contract="MERGE_SPEC v1.78 F-B row and 'F-B layout'; v1.68 BC4, BC5, BC9, BC11; v1.75 GB8",
        created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        code=dict(tag="gate-P4", commit=wt["head"], worktree=wt["worktree"], parcels_version=wt["parcels_version"],
                  reference="fork CPU build at tag gate-P4 in a detached worktree (parcels imported from its src/, asserted)"),
        sampler=dict(path="bench/release_case2.py", function="draw_case2_starts", commit=rel["sampler_commit"], sha256=rel["sampler_sha256"],
                     layout="c", n=N, seed=SEED, mesh_sha256=rel["mesh_sha256"]),
        release_file=dict(name=REL_NAME, sha256=rel["sha256"]),
        run_config=dict(dt_s=DT, output_interval_s=SEG, w_source="continuity", w_surface="residual", on_exhausted="stop", t_start_s=0.0,
                        runtime_s=RUNTIME, forcing="M31 records 0-10 (the M31 files; 10 days = 864000 s from t = 0)", n_particles=N,
                        release_time="all t = 0.0 (timedelta64[s]); particle_id = release file order",
                        outputs="traj.parquet = ParticleFile(outputdt = 14400 s, mode w); final_state.npz = kelp_state by ascending particle_id"),
        inputs=inputs, files=files, bc9_counts=counts,
        self_checks=sc, self_checks_all_ok=ok,
        script=str(SELF), script_sha256=P4.sha(SELF), producing_scripts=[dict(path=str(p), sha256=P4.sha(p)) for p in (SELF, MAIN / "oracle" / "p5_cpu_wrap.py",
                                                                                                                       MAIN / "oracle" / "p4_cpu_reference.py")],
        repo_git_head_at_release_draw=rel["main_head"], sampler_git_status=rel["sampler_git_status"],
        commands=["cd /home/danliba/parcels-gpu; orchestra/bin/run python oracle/p5_cpu_boundary.py --part release",
                  "cd /home/danliba/bench-runs/p5o1/wt-gate-P4; python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user "
                  "--scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p5_cpu_boundary.py --part run",
                  "cd /home/danliba/parcels-gpu; orchestra/bin/run python oracle/p5_cpu_boundary.py --part finalize"],
        runs=dict(release=dict(seconds=rel["seconds"]), run=dict(seconds=run["seconds"], seconds_run_only=run["seconds_run"], peak_rss_mb=run["peak_rss_mb"])),
        seeds="numpy.random.default_rng(20131001) inside draw_case2_starts; the CPU run draws nothing",
        env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, numba=numba.__version__, pandas=pandas.__version__,
                 pyarrow=pyarrow.__version__, xarray=xarray.__version__, env="orchestra/bin/run (.pixi/envs/default); sampler from main's src/, run from the worktree's src/"))
    with open(OUT / "PROVENANCE.json", "w") as f:
        json.dump(prov, f, indent=1, default=str)
    print("PROVENANCE.json written; all self-checks ok:", ok)
    if not ok:
        sys.exit(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True, choices=["release", "run", "finalize"])
    a = ap.parse_args()
    {"release": part_release, "run": part_run, "finalize": finalize}[a.part]()


if __name__ == "__main__":
    main()
