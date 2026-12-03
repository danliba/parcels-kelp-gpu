"""Child process of tests/contract/stream/test_g54_looped_run.py (P5 G5.4; MERGE_SPEC v1.73 SK3-SK7, v1.69 FW6, v1.60 GS2). Started by the test through
orchestra/bin/run (never by check.py) under the GPU lock the suite's check.py run holds; it owns the only CUDA context of its time (the parent closed its own, CX5).
It asserts nothing: it writes one JSON (--out/result.json, rewritten after every sample) and the files named below; the test asserts.

  g54_child.py --mode run    --out DIR
  g54_child.py --mode resume --out DIR --ckpt PATH

Mode run: the SK7 scenario (see _looplib.py): GPU build, M31 in cycle mode, 32 days, 20,000 layout-(a) releases per day at days 0 .. 31 (640,000 ids), a user lifetime
kernel deleting at age >= 10 days (SL7 idiom; the child keeps the set of deleted ids), PARCELS_KELP_CAPACITY = 275,000, PARCELS_KELP_OUTPUT_MODE = async (resolved first:
the scenario is an async run, so a build that does not resolve it stops here), outputs every 24 h, execute segments (_looplib.segment_ends(); every segment has its own
Parquet file seg_<t_end>.parquet), a checkpoint split.npz at t = 2,635,200 s (inside the wrap bracket (30, 0)), a control checkpoint day3.npz at day 3, a final
checkpoint final.npz at day 32. At each day boundary: the ledger's current_bytes (kelp_device_memory), host RSS right after execute returned, device-wide used (cuMemGetInfo),
the SK5 facts (_looplib.slot_facts), the run clock. result.json: plan, samples, loads (PrefetchStats.loads), final clock, OutputStats, run time.
Mode resume: resume_from_checkpoint of split.npz, the segments after the split (the same segment files names), final.npz at day 32, the PrefetchStats.loads after
the first segment (the cold loads of the resume, RD2 / RT6), the clock.
"""
import argparse
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # _looplib, _streamlib
sys.path.insert(0, str(HERE.parents[1] / "gpu"))      # _gpulib, _g42lib
sys.path.insert(0, str(HERE.parents[1]))              # p2lib, p0lib, p1lib

import numpy as np  # noqa: E402

import parcels.gpu.cuda  # noqa: E402,F401  (DM7: the NumPy shim before any kernel compile)

import _gpulib as G  # noqa: E402
import _looplib as LL  # noqa: E402
import _streamlib as S  # noqa: E402
import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.gpu.device.interfaces as di  # noqa: E402
import parcels.gpu.stream.interfaces as si  # noqa: E402
import parcels.kelp.io.interfaces as kio  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402

DT, DAY = LL.DT, LL.DAY
AGE = parcels.Particle.add_variable(parcels.Variable("age", dtype=np.float64, initial=0.0))
LIFETIME_S = LL.SK7["lifetime_days"] * DAY


def make_lifetime():
    """SL7 idiom as a Parcels kernel: age += dt; Delete where age >= LIFETIME_S. Returns (kernel, the set of ids it has deleted)."""
    deleted = set()

    def Lifetime(particles, fieldset):                       # noqa: N802 (Parcels kernel naming)
        particles.age = particles.age + particles.dt
        old = particles.age >= LIFETIME_S
        if np.any(old):
            deleted.update(np.asarray(particles.particle_id)[old].tolist())
        particles.state = np.where(old, parcels.StatusCode.Delete, particles.state)

    return Lifetime, deleted


def rss_bytes() -> int:
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    return -1


def device_used() -> int:
    from numba import cuda
    free, total = cuda.current_context().get_memory_info()
    return int(total - free)


def segment_file(out: Path, t_end: float) -> Path:
    return out / f"seg_{int(t_end)}.parquet"


def execute_segment(pset, kernels, out, t_start, t_end):
    pf = parcels.ParticleFile(segment_file(out, t_end), outputdt=LL.SK7["outputdt"], mode="w")
    pset.execute(kernels, dt=DT, runtime=float(t_end - t_start), output_file=pf, verbose_progress=False)


def mesh_fieldset():
    return S.m31_fieldset()


def run_mode(out: Path, res: dict):
    work = Path(tempfile.mkdtemp(prefix="g54_run_"))
    res["output_mode_resolved"] = si.resolve_output_mode(os.environ, "cuda")        # a build without the Phase 5 resolver stops here (before any stepping)
    t_setup = time.perf_counter()
    lon, lat, z = LL.draw_layout_a(LL.N_RELEASED)
    t_rel = np.repeat(np.arange(LL.SK7["days"]) * int(DAY), LL.SK7["per_day"]).astype(np.int64).astype("timedelta64[s]")
    fs = mesh_fieldset()
    pset = parcels.ParticleSet(fieldset=fs, pclass=AGE, x=lon, y=lat, z=z, t=t_rel)
    lifetime, deleted = make_lifetime()
    kernels = [ri.AdvectionRK4_3D_KELP, lifetime]
    res["setup_s"] = time.perf_counter() - t_setup
    from numba import cuda
    cuda.current_context()
    res["device_wide_baseline"] = device_used()
    res["samples"] = []
    t_prev = 0.0
    deleted_prev = np.zeros(0, np.int64)                     # the ids deleted at the previous sample (SK5 (4))
    t_run = time.perf_counter()
    for t_end in LL.segment_ends():
        execute_segment(pset, kernels, out, t_prev, t_end)
        rss = rss_bytes()                                    # right after the segment's output write completed (execute closes the file on return)
        if t_prev == 0.0:
            plan = di.kelp_device_plan(pset)
            res["plan"] = dict(total_bytes=int(plan.total_bytes), capacity=int(plan.capacity), capacity_source=plan.capacity_source,
                               staging_bytes=int(plan.staging_bytes), ring_depth=int(plan.ring_depth))
        if LL.is_day_boundary(t_end):
            clock = kio.kelp_run_clock(pset)
            soa = ri.kelp_state(pset)
            deleted_now = np.fromiter(deleted, np.int64, len(deleted))
            facts = LL.slot_facts(soa, deleted_now, clock.next_id, deleted_prev)
            deleted_prev = deleted_now
            s = dict(day=LL.day_of(t_end), t=float(t_end), ledger_current=int(di.kelp_device_memory(pset).current_bytes), rss_bytes=rss,
                     device_used=device_used(), lookahead_steps=int(clock.lookahead_steps), dt=float(clock.dt), step_next=int(clock.step_next), **facts)
            res["samples"].append(s)
            res["elapsed_s"] = time.perf_counter() - t_run
            (out / "result.json").write_text(json.dumps(res))
        if t_end == LL.SK7["split_s"]:
            kio.write_checkpoint(pset, str(out / "split.npz"), overwrite=True)
        if t_end == 3 * DAY:
            kio.write_checkpoint(pset, str(out / "day3.npz"), overwrite=True)
        t_prev = t_end
    kio.write_checkpoint(pset, str(out / "final.npz"), overwrite=True)
    clock = kio.kelp_run_clock(pset)
    res["final_clock"] = dict(t=float(clock.t), step_next=int(clock.step_next), next_id=int(clock.next_id), capacity=int(clock.capacity))
    res["loads"] = [int(x) for x in di.kelp_prefetch_stats(pset).loads]
    res["prefetch"] = dict(late_count=int(di.kelp_prefetch_stats(pset).late_count), missing=int(di.kelp_prefetch_stats(pset).missing))
    ost = si.kelp_output_stats(pset)
    res["output_stats"] = dict(mode=ost.mode, writes=int(ost.writes), rows=int(ost.rows), backpressure_count=int(ost.backpressure_count))
    res["deleted_total"] = len(deleted)
    res["run_s"] = time.perf_counter() - t_run
    res["done"] = True


def resume_mode(out: Path, ckpt: str, res: dict):
    fs = mesh_fieldset()
    pset = kio.resume_from_checkpoint(fs, AGE, ckpt)
    lifetime, deleted = make_lifetime()
    kernels = [ri.AdvectionRK4_3D_KELP, lifetime]
    clock = kio.kelp_run_clock(pset)
    res["clock_at_resume"] = dict(t=float(clock.t), step_next=int(clock.step_next), next_id=int(clock.next_id), capacity=int(clock.capacity))
    t_prev = float(clock.t)
    first = True
    for t_end in [e for e in LL.segment_ends() if e > t_prev]:
        execute_segment(pset, kernels, out, t_prev, t_end)
        if first:
            res["loads_after_first_segment"] = [int(x) for x in di.kelp_prefetch_stats(pset).loads]
            first = False
        t_prev = t_end
    kio.write_checkpoint(pset, str(out / "final.npz"), overwrite=True)
    clock = kio.kelp_run_clock(pset)
    res["final_clock"] = dict(t=float(clock.t), step_next=int(clock.step_next), next_id=int(clock.next_id), capacity=int(clock.capacity))
    res["loads"] = [int(x) for x in di.kelp_prefetch_stats(pset).loads]
    res["done"] = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["run", "resume"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--ckpt")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {"mode": a.mode, "pid": os.getpid()}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            capacity = LL.SK7["capacity"] if a.mode == "run" else None
            with G.gpu_run_env(tmp, capacity=capacity, on_exhausted="cycle"), G.env_vars(**{si.OUTPUT_MODE_ENV: "async"}):
                res["device"] = G.device_name_of_run()
                if a.mode == "run":
                    run_mode(out, res)
                else:
                    resume_mode(out, a.ckpt, res)
    except BaseException:                                    # noqa: BLE001  (the test reads the traceback)
        res["error"] = traceback.format_exc()
    (out / "result.json").write_text(json.dumps(res))
    print(json.dumps({k: v for k, v in res.items() if k not in ("samples", "loads")})[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
