"""GS1 child of the gpu suite (MERGE_SPEC v1.60 GS1, GS2; v1.51 AS3 / AS4; v1.55 TM2; used by the G4.4 / G4.5 tests of P4-T4d through the conftest's `gs1_result`).

The scenario, run once per session in this fresh process: Peru W10, continuity + residual, dt 1200 s, 1 simulated day (72 steps), 2 000 000 particles
released at t = 0 at the 30 benchmark release points round robin at 300 m (bench case 1's rule, seed 20131001: bench/release.py `draw_points`), a user
lifetime kernel deleting ONLY the particles with an even particle_id at age >= 43200 s (D-143, OPEN-81; SL7 idiom: the 1,000,000 even ids become RETIRED slots in step 36,
the 1,000,000 odd ids stay, so all 72 steps run and the per-step sync of HD2 (iv) occurs), a ParticleFile every 4 h in the work
directory, PARCELS_KELP_CAPACITY unset (default plan: capacity 2 500 000, depth 4), PARCELS_KELP_DEVICE = cuda (set by the parent).

Writes ONE JSON (--out) with: the plan (AS3), `device_memory_usage()` at the end (current, peak, by tag), the AS4 (2) device-wide samples (cuMemGetInfo free /
total before the run, at the end, and the minimum sampled at every execute call boundary is not available from outside, so before / after only), `kelp_launch_stats`
(launches, jit_s), `kelp_prefetch_stats`, the number of distinct ids written at step 0, the wall time (perf_counter) and the host peak RSS of this process.
It asserts nothing: the G4.4 / G4.5 tests read the JSON. P4-T4e added `pid`, `nvidia_smi_used_mib_before_context`, `device_wide_baseline` (after context creation) and `device_wide_min_free_sampled` (AS4 (2)).
It has not been run against an implementation by the author (there is none at P4-T4c / T4e).
"""
import argparse
import dataclasses
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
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


def nvidia_smi_used_mib():
    """AS4 (2): the outside baseline from `nvidia-smi --query-gpu=memory.used` if the tool exists (None otherwise)."""
    exe = shutil.which("nvidia-smi")
    if exe is None:
        return None
    try:
        p = subprocess.run([exe, "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=60)
        return float(p.stdout.strip().splitlines()[0]) if p.returncode == 0 and p.stdout.strip() else None
    except (OSError, ValueError, subprocess.SubprocessError, IndexError):
        return None


class FreeSampler:
    """AS4 (2): cuMemGetInfo free sampled by a daemon thread every 0.25 s during the run (the sampling points are counted, not timed;
    the interval is a pacing wait only). Keeps the minimum free bytes and the number of samples; an error ends the sampling (the test then
    sees too few samples)."""

    def __init__(self):
        self.min_free = None
        self.n = 0
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True, name="gs1-free-sampler")

    def _loop(self):
        try:
            while not self._stop.is_set():
                f = device_wide()["free_bytes"]
                self.min_free = f if self.min_free is None else min(self.min_free, f)
                self.n += 1
                self._stop.wait(0.25)
        except Exception:                                   # noqa: BLE001  (sampling is best effort; the test counts the samples)
            pass

    def start(self):
        self._t.start()

    def stop(self):
        self._stop.set()
        self._t.join(timeout=30)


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
        particles.state = np.where((particles.age >= LIFE_S) & (np.asarray(particles.particle_id) % 2 == 0), parcels.StatusCode.Delete, particles.state)

    out = {"n_particles": N_PARTICLES, "device_env_ok": device == "cuda", "pid": os.getpid()}
    out["nvidia_smi_used_mib_before_context"] = nvidia_smi_used_mib()
    with tempfile.TemporaryDirectory() as tmp:
        with G.gpu_run_env(tmp):                              # capacity unset: the default plan
            out["device_wide_before_context"] = None
            from numba import cuda
            cuda.current_context()                            # AS4 (2): the baseline is sampled right after context creation
            out["device_wide_baseline"] = device_wide()
            sampler = FreeSampler()
            sampler.start()
            pfile = parcels.ParticleFile(work / "gs1.parquet", outputdt=OUTPUT_DT_S, mode="w")
            t1 = time.perf_counter()
            pset.execute([ri.AdvectionRK4_3D_KELP, Lifetime], dt=G.DT, runtime=G.DAY, output_file=pfile, verbose_progress=False)
            out["execute_s"] = time.perf_counter() - t1
            sampler.stop()
            out["device_wide_min_free_sampled"] = {"min_free_bytes": sampler.min_free, "n_samples": sampler.n}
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
