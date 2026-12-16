"""Child process of the G4.1 resume cases (MERGE_SPEC v1.54 RD2, RD5; tests/contract/gpu/test_g41_resume.py). Asserts nothing: the test compares the files.

Started by the test through orchestra/bin/run (never by check.py, MP3) under the GPU lock that check.py holds around the whole suite; the parent closes its
own CUDA context first (CX5, RD4), so this process is the only one using the context while it runs. Read-only inputs: the F-C checkpoint, the W10 forcing.

  python gpu_resume_child.py --mode {cpu2gpu, gpu_ckpt, gpu2cpu} --out DIR [--ckpt-in PATH] [--n-seg 30]

cpu2gpu : PARCELS_KELP_DEVICE = cuda (set by the parent): resume_from_checkpoint(fieldset, Particle, ckpt-in); dump the bookkeeping right after the resume (at_resume.npz:
          slot_state, particle_id, queue arrays, clock); then n-seg segments of 14400 s, kelp_state by particle_id after each (states.npz); info.json.
gpu_ckpt: PARCELS_KELP_DEVICE = cuda: the golden release set from t = 0, n-seg segments, write_checkpoint at the end (ckpt.npz) and the kelp_state at that moment (at_write.npz).
gpu2cpu : PARCELS_KELP_DEVICE unset (the CPU build): resume from ckpt-in, bookkeeping dump, n-seg segments, as cpu2gpu.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # tests/contract/gpu (_gpulib)
sys.path.insert(0, str(HERE.parents[1]))              # tests/contract (p2lib, p0lib)

import os  # noqa: E402

import numpy as np  # noqa: E402

MODE_GPU = os.environ.get("PARCELS_KELP_DEVICE") == "cuda"
if MODE_GPU:
    import parcels.gpu.cuda  # noqa: E402,F401  (DM7: the NumPy shim before any kernel compile)

import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.kelp.io.interfaces as kio  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402

COLS = ("lon", "lat", "z", "kelp_status", "failure_reason", "state")


def by_id(pset):
    soa = ri.kelp_state(pset)
    live = np.nonzero(soa.particle_id >= 0)[0]
    order = live[np.argsort(soa.particle_id[live], kind="stable")]
    out = {"particle_id": np.array(soa.particle_id[order], np.int64)}
    for c in COLS:
        out[c] = np.array(getattr(soa, c)[order])
    return out


def bookkeeping(pset):
    soa = ri.kelp_state(pset)
    q = kio.kelp_release_queue(pset)
    c = kio.kelp_run_clock(pset)
    return dict(slot_state=np.array(soa.slot_state), particle_id=np.array(soa.particle_id), queue_particle_id=np.array(q.particle_id),
                queue_lon=np.array(q.lon), queue_lat=np.array(q.lat), queue_z=np.array(q.z), queue_t_release=np.array(q.t_release),
                clock_f8=np.array([c.t_run_start, c.dt, c.t], np.float64),
                clock_i8=np.array([c.step_next, c.next_id, c.capacity, c.lookahead_steps], np.int64))


def run_segments(pset, n_seg):
    rows = []
    for _ in range(n_seg):
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=p2lib.DT, runtime=p2lib.SEGMENT_S, verbose_progress=False)
        rows.append(by_id(pset))
    out = {k: np.stack([r[k] for r in rows]) for k in rows[0]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["cpu2gpu", "gpu_ckpt", "gpu2cpu"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--ckpt-in")
    ap.add_argument("--n-seg", type=int, default=30)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    info = {"mode": a.mode, "device_env": os.environ.get("PARCELS_KELP_DEVICE")}
    if MODE_GPU:                                       # fail at once on a build without the device module, before any stepping
        import parcels.gpu.device.interfaces as di0
        info["device"] = di0.resolve_device()
    fs = p2lib.make_fieldset()
    with tempfile.TemporaryDirectory() as tmp:
        cfg = p2lib.default_config(Path(tmp))
        with p2lib.kelp_env(config=cfg):
            if a.mode == "gpu_ckpt":
                rel = p2lib.release_set()
                pset = parcels.ParticleSet(fieldset=fs, x=rel[:, 0], y=rel[:, 1], z=rel[:, 2])
            else:
                pset = kio.resume_from_checkpoint(fs, parcels.Particle, a.ckpt_in)
                np.savez(out / "at_resume.npz", **bookkeeping(pset))
                if MODE_GPU:
                    import parcels.gpu.device.interfaces as di
                    plan = di.kelp_device_plan(pset)
                    info["capacity_source"] = plan.capacity_source
                    info["plan_capacity"] = int(plan.capacity)
                    info["loads_at_resume"] = list(di.kelp_prefetch_stats(pset).loads)
            states = run_segments(pset, a.n_seg)
            np.savez(out / "states.npz", **states)
            if MODE_GPU:
                import parcels.gpu.device.interfaces as di
                info["loads_end"] = list(di.kelp_prefetch_stats(pset).loads)
            if a.mode == "gpu_ckpt":
                np.savez(out / "at_write.npz", **by_id(pset), **{f"bk_{k}": v for k, v in bookkeeping(pset).items()})
                kio.write_checkpoint(pset, str(out / "ckpt.npz"), overwrite=True)
    (out / "info.json").write_text(json.dumps(info))


if __name__ == "__main__":
    main()
