"""Child process of tests/contract/stream/test_g42d_builtin_lifetime_gpu.py (P5b G4.2d sync_points and host_work; MERGE_SPEC v1.79 BL5, v1.47 HD2 / HD4, v1.63 SB1 / SB3,
v1.60 GS2). Started by the test through orchestra/bin/run (never by check.py) under the GPU lock the suite's check.py run holds; it owns the only CUDA context of its time
(the parent closed its own, CX5). It asserts nothing: it writes one JSON (--out/result.json); the test asserts. The identity and restart runs use the runloop suite's
bl_driver.py instead.

  g42d_child.py --mode sync_points --out DIR
      plain GPU run (kernels [AdvectionRK4_3D_KELP] only, no Python user kernel) on W10, 3 days, daily releases of 1,000 at days 0, 1, 2, lifetime_s = 1 day (86,400 s),
      outputdt 4 h (18 execute calls), PARCELS_KELP_CAPACITY = season_capacity (margin 0.25). Read from kelp_prefetch_stats BEFORE any kelp_state call: the transfers
      {key: [count, bytes]}, the loads; afterwards the clock and the number of particles left.
  g42d_child.py --mode host_work --out DIR
      GPU run on W10 of 3 days with 10 particles active from t = 0 and 1,000,000 queued for release at day 9 (lifetime_s = 1 day: the 10 retire in step 71), no Python user
      kernel, PARCELS_KELP_CAPACITY = 256; numpy's searchsorted, isin, sort, argsort, unique, concatenate, copy, ndarray.copy, nonzero, flatnonzero and where wrapped to record,
      per step, the largest argument length of calls made from parcels.kelp.* and parcels.gpu.* modules (the first execute call, K3 setup, is not recorded; calls 2..216
      are one step each). Written: every recorded call of length >= 1000 (and the largest length per step), the time of every step, the retirement step's index.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # _bllib, _streamlib
sys.path.insert(0, str(HERE.parents[1] / "gpu"))      # _gpulib, _g42lib
sys.path.insert(0, str(HERE.parents[1]))              # p2lib, p0lib
sys.path.insert(0, str(HERE.parents[1] / "runloop"))  # _bl, _rl

import numpy as np  # noqa: E402

import parcels.gpu.cuda  # noqa: E402,F401  (DM7: the NumPy shim before any kernel compile)

import _bl  # noqa: E402
import _bllib as BL  # noqa: E402
import _rl  # noqa: E402
import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.gpu.device.interfaces as di  # noqa: E402
import parcels.kelp.io.interfaces as kio  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402

DAY, DT = _bl.DAY, _bl.DT
N_STEPS = 216


def sync_points(out: Path, res: dict):
    n_per_day = 1000
    lon, lat, z = _rl.positions(0, 3 * n_per_day)
    t = np.repeat(np.arange(3) * DAY, n_per_day)
    fs = p2lib.make_fieldset()
    res["capacity"] = int(di.season_capacity(t, DAY, DT))
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _bl.write_cfg(Path(tmp) / "cfg.toml", lifetime=DAY)
        with p2lib.kelp_env(config=cfg), _rl.capacity_env(res["capacity"]):
            res["device"] = di.resolve_device()
            pset = _rl.make_set(fs, lon, lat, z, t, parcels.Particle)
            pf = parcels.ParticleFile(Path(tmp) / "sync.parquet", outputdt=14400.0, mode="w")
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=3 * DAY, output_file=pf, verbose_progress=False)
            stats = di.kelp_prefetch_stats(pset)                          # before any kelp_state call (HD2 (v) would add a D2H)
            res["transfers"] = {k: [int(v[0]), int(v[1])] for k, v in stats.transfers.items()}
            res["loads"] = [int(x) for x in stats.loads]
            res["n_wait"] = len(stats.wait_s)
            clock = kio.kelp_run_clock(pset)
            res["step_next"] = int(clock.step_next)
            res["n_in_pset"] = int(len(pset))
            soa = ri.kelp_state(pset)
            res["retired_slots_at_end"] = int((soa.slot_state == ri.SlotState.RETIRED).sum())
            res["active_slots_at_end"] = int((soa.slot_state == ri.SlotState.ACTIVE).sum())
            res["transfers_after_kelp_state"] = {k: [int(v[0]), int(v[1])] for k, v in di.kelp_prefetch_stats(pset).transfers.items()}


def host_work(out: Path, res: dict):
    n_queued, n_active, capacity = 1_000_000, 10, 256
    rel = p2lib.release_set()
    k = np.arange(n_active + n_queued) % len(rel)
    lon, lat, z = rel[k, 0].copy(), rel[k, 1].copy(), rel[k, 2].copy()
    t = np.concatenate([np.zeros(n_active), np.full(n_queued, 9 * DAY)])
    fs = p2lib.make_fieldset()
    rec = BL.Recorder()
    originals = {n: getattr(np, n) for n in BL.FUNCS}
    steps, secs = [], []
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _bl.write_cfg(Path(tmp) / "cfg.toml", lifetime=DAY)
        with p2lib.kelp_env(config=cfg), _rl.capacity_env(capacity):
            res["device"] = di.resolve_device()
            pset = _rl.make_set(fs, lon, lat, z, t, parcels.Particle)
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=DT, verbose_progress=False)       # K3 setup, step 0: not recorded
            try:
                for n in BL.FUNCS:
                    setattr(np, n, rec.wrap(n, originals[n]))
                sys.setprofile(rec.profile)
                for _ in range(1, N_STEPS):
                    rec.calls = []
                    t0 = time.perf_counter()
                    pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=DT, verbose_progress=False)
                    secs.append(time.perf_counter() - t0)
                    steps.append(list(rec.calls))
            finally:
                sys.setprofile(None)
                for n, fn in originals.items():
                    setattr(np, n, fn)
            clock = kio.kelp_run_clock(pset)
            q = kio.kelp_release_queue(pset)
            soa = ri.kelp_state(pset)
            res["step_next"] = int(clock.step_next)
            res["queue"] = int(q.particle_id.size)
            res["active"] = int((soa.slot_state == ri.SlotState.ACTIVE).sum())
            res["retired"] = int((soa.slot_state == ri.SlotState.RETIRED).sum())
            res["n_in_pset"] = int(len(pset))
    res["n_steps_recorded"] = len(steps)
    res["n_recorded_calls"] = int(sum(len(s) for s in steps))
    res["largest_per_step"] = [int(max([c[1] for c in s] + [0])) for s in steps]
    res["large_calls"] = [[k + 1, c[0], int(c[1]), c[2]] for k, s in enumerate(steps) for c in s if c[1] >= 1000]
    res["step_s"] = [float(x) for x in secs]
    res["retirement_call_index"] = 70            # steps[k] is step k + 1, so step 71 is index 70
    res["recorder_problems"] = BL.recorder_problems()


def legacy_lifetime(out: Path, res: dict, ckpt_in: str):
    """P5-T4l (P5b.G4.2d legacy_checkpoint): resume the legacy checkpoint `ckpt_in` on the GPU build, as ck13_driver.py does (default config: continuity + fixw, default Particle class), without
    stepping, and report the checkpoint's meta config keys and the resumed set's kelp_run_config(pset).lifetime_s (read with getattr: a build without the field reports MISSING)."""
    fs = p2lib.make_fieldset()
    res["meta_config"] = {k: v for k, v in kio.read_checkpoint(ckpt_in).meta["config"].items()}
    with tempfile.TemporaryDirectory() as tmp:
        cfg = p2lib.default_config(Path(tmp))
        with p2lib.kelp_env(config=cfg):
            res["device"] = di.resolve_device()
            pset = kio.resume_from_checkpoint(fs, parcels.Particle, ckpt_in)
            cfg_run = ri.kelp_run_config(pset)
            has = hasattr(cfg_run, "lifetime_s")
            res["has_lifetime_s_field"] = bool(has)
            res["lifetime_s"] = getattr(cfg_run, "lifetime_s", None)
            res["step_next"] = int(kio.kelp_run_clock(pset).step_next)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["sync_points", "host_work", "legacy_lifetime"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--ckpt-in")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"mode": a.mode}
    path = out / "result.json"
    try:
        kio.resolve_capacity(1, {})                 # fail fast on the stubs
        if a.mode == "legacy_lifetime":
            legacy_lifetime(out, res, a.ckpt_in)
        else:
            (sync_points if a.mode == "sync_points" else host_work)(out, res)
        res["done"] = True
    except BaseException:                            # noqa: BLE001 (the traceback is the result)
        import traceback
        res["error"] = traceback.format_exc()
        path.write_text(json.dumps(res))
        raise
    path.write_text(json.dumps(res))


if __name__ == "__main__":
    main()
