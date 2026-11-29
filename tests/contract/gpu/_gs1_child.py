"""GS1 child of the gpu suite (MERGE_SPEC v1.60 GS1, GS2; v1.51 AS3 / AS4; v1.55 TM2; used by the G4.4 / G4.5 tests of P4-T4d through the conftest's `gs1_result`).

The scenario, run once per session in this fresh process: Peru W10, continuity + residual, dt 1200 s, 1 simulated day (72 steps), 2 000 000 particles
released at t = 0 at the 30 benchmark release points round robin at 300 m (bench case 1's rule, seed 20131001: bench/release.py `draw_points`), a user
lifetime kernel deleting at age >= 43200 s (SL7 idiom: RETIRED slots and the per-step sync of HD2 (iv) occur), a ParticleFile every 4 h in the work
directory, PARCELS_KELP_CAPACITY unset (default plan: capacity 2 500 000, depth 4), PARCELS_KELP_DEVICE = cuda (set by the parent).

Writes ONE JSON (--out) with: the plan (AS3), `device_memory_usage()` at the end (current, peak, by tag), the AS4 (2) device-wide samples (cuMemGetInfo free /
total before the run, at the end, and the minimum sampled at every execute call boundary is not available from outside, so before / after only), `kelp_launch_stats`
(launches, jit_s), `kelp_prefetch_stats`, the number of distinct ids written at step 0, the wall time (perf_counter) and the host peak RSS of this process.
It asserts nothing: the G4.4 / G4.5 tests read the JSON. It has not been run against an implementation by the author (there is none at P4-T4c).
"""
import argparse
import dataclasses
import importlib.util
import json
import resource
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                         # _gpulib
sys.path.insert(0, str(HERE.parent))                  # tests/contract (p2lib, p0lib)

import numpy as np  # noqa: E402

import parcels.gpu.cuda  # noqa: E402,F401  (DM7: the NumPy shim before any kernel compile)

import _gpulib as G  # noqa: E402
import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.gpu.cuda.interfaces as ci  # noqa: E402
import parcels.gpu.device.interfaces as di  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402

N_PARTICLES = 2_000_000
LIFE_S = 43200.0
OUTPUT_DT_S = 14400.0
AGE = parcels.Particle.add_variable(parcels.Variable("age", dtype=np.float64, initial=0.0))


def bench_release(n):
    spec = importlib.util.spec_from_file_location("bench_release", str(G.REPO / "bench" / "release.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    lon, lat, _ = mod.draw_points()
    idx = np.arange(n) % mod.N_POINTS
    return lon[idx].astype(np.float64), lat[idx].astype(np.float64), np.full(n, mod.DEPTH_M, np.float64)


def plain(obj):
    if dataclasses.is_dataclass(obj):
        return {f.name: plain(getattr(obj, f.name)) for f in dataclasses.fields(obj)}
    if isinstance(obj, dict):
        return {str(k): plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [plain(v) for v in obj]
    if isinstance(obj, np.generic):
        return obj.item()
    return obj


def device_wide():
    from numba import cuda
    free, total = cuda.current_context().get_memory_info()
    return {"free_bytes": int(free), "total_bytes": int(total)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--workdir", required=True)
    a = ap.parse_args()
    work = Path(a.workdir)
    t0 = time.perf_counter()
    device = G.device_name_of_run()                       # fails at once on a build without the device module
    lon, lat, z = bench_release(N_PARTICLES)
    fs = p2lib.make_fieldset()
    pset = parcels.ParticleSet(fs, pclass=AGE, x=lon, y=lat, z=z)

    def Lifetime(particles, fieldset):                         # noqa: N802
        particles.age = particles.age + particles.dt
        particles.state = np.where(particles.age >= LIFE_S, parcels.StatusCode.Delete, particles.state)

    out = {"n_particles": N_PARTICLES, "device_env_ok": device == "cuda"}
    with tempfile.TemporaryDirectory() as tmp:
        with G.gpu_run_env(tmp):                              # capacity unset: the default plan
            out["device_wide_before_context"] = None
            pfile = parcels.ParticleFile(work / "gs1.parquet", outputdt=OUTPUT_DT_S, mode="w")
            t1 = time.perf_counter()
            pset.execute([ri.AdvectionRK4_3D_KELP, Lifetime], dt=G.DT, runtime=G.DAY, output_file=pfile, verbose_progress=False)
            out["execute_s"] = time.perf_counter() - t1
            out["device_wide_after_run"] = device_wide()
            out["plan"] = plain(di.kelp_device_plan(pset))
            out["device_memory_usage"] = plain(ci.device_memory_usage())
            out["prefetch_stats"] = plain(di.kelp_prefetch_stats(pset))
            out["launch_stats"] = plain(di.kelp_launch_stats(pset))
    import pyarrow.parquet as pq
    first = pq.ParquetFile(str(work / "gs1.parquet")).read_row_group(0)
    t = first.column("t").to_numpy()
    ids = first.column("particle_id").to_numpy()
    out["n_ids_written_at_step_0"] = int(len(np.unique(ids[t == t.min()])))
    out["wall_s"] = time.perf_counter() - t0
    out["host_peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    Path(a.out).write_text(json.dumps(out))


if __name__ == "__main__":
    main()
