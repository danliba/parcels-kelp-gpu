"""Process driver of the G3.3 continuation cases (MERGE_SPEC v1.34 CK13; tests/contract/runloop/test_g33_continuation.py).

Runs one segment of a case in ONE process (CK13 "new process"): builds the fieldset (p2lib.make_fieldset), builds the set or
resumes it from a checkpoint, executes, writes one Parquet file per execute call and a state dump (bit-exact arrays) at the end
of every call, optionally writes a checkpoint at the end. Never started by check.py (MP3); the tests start it through
orchestra/bin/run. It asserts nothing: the test files compare the dumps and files.

  python ck13_driver.py --case {w10k,sl8} --tag T --out DIR --from-step S --to-step E [--ckpt-in P] [--ckpt-out Q]
                        [--cuts N ...]

case w10k : the G2.1 10 000-particle release set, default Particle class, kernels [AdvectionRK4_3D_KELP], outputdt 14400 s;
            one execute call over [S, E) steps (U, "unbroken"), or split at the steps in --cuts (the in-process control U').
case sl8  : the SL8 scenario with its extras (the F-E S3 particle as id 600, one NaN write into the Parcels x of id 250 at
            step 150 (R31), those two ids never deleted), capacity 400 (PARCELS_KELP_CAPACITY), user kernels [KELP, lifetime
            2 days, nan_writer], outputdt 21600 s, daily execute calls (day = 72 steps), `add` of the 50 particles at step
            216; the range [S, E) must be whole days.
Files: <out>/<tag>_call<k>.parquet (k = index of the call in this process), <out>/<tag>_s<step>.npz (state dump after the
call that ends at that step), <out>/<tag>_ckpt.npz (--ckpt-out), <out>/<tag>_info.json.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # tests/contract/runloop (_rl)
sys.path.insert(0, str(HERE.parents[1]))              # tests/contract (p2lib, p0lib)

import numpy as np  # noqa: E402

import _rl  # noqa: E402
import p2lib  # noqa: E402
import parcels  # noqa: E402
import parcels.kelp.io.interfaces as kio  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402

SL8_CAPACITY = 400


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True, choices=["w10k", "sl8"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--from-step", type=int, required=True)
    ap.add_argument("--to-step", type=int, required=True)
    ap.add_argument("--ckpt-in")
    ap.add_argument("--ckpt-out")
    ap.add_argument("--cuts", type=int, nargs="*", default=[])
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    # fail fast on the stubs instead of after minutes of stepping (a call of a bound name that must exist)
    kio.resolve_capacity(1, {})

    t0 = time.time()
    fs = p2lib.make_fieldset()
    w10k = a.case == "w10k"
    pclass = parcels.Particle if w10k else _rl.AGE
    kernels = [ri.AdvectionRK4_3D_KELP] if w10k else [ri.AdvectionRK4_3D_KELP, _rl.lifetime_kernel(2 * _rl.DAY, (_rl.NAN_ID, _rl.S3_ID)),
                                                      _rl.nan_writer()]
    outputdt = 14400.0 if w10k else 21600.0
    added = None
    with tempfile.TemporaryDirectory() as tmp:
        cfg = p2lib.default_config(Path(tmp))
        env_cap = None if w10k else SL8_CAPACITY
        with p2lib.kelp_env(config=cfg), _rl.capacity_env(env_cap):
            if a.ckpt_in:
                pset = kio.resume_from_checkpoint(fs, pclass, a.ckpt_in)
                if not w10k:
                    _, added = _rl.sl8_build(fs, extras=True, pclass=pclass)
            elif w10k:
                rel = p2lib.release_set()
                pset = parcels.ParticleSet(fieldset=fs, x=rel[:, 0], y=rel[:, 1], z=rel[:, 2])
            else:
                pset, added = _rl.sl8_build(fs, extras=True, pclass=pclass)

            if w10k:
                bounds = [a.from_step] + sorted(c for c in a.cuts if a.from_step < c < a.to_step) + [a.to_step]
            else:
                bounds = list(range(a.from_step, a.to_step + 1, _rl.STEPS_PER_DAY))
            for k, (s0, s1) in enumerate(zip(bounds[:-1], bounds[1:])):
                if not w10k and s0 == 3 * _rl.STEPS_PER_DAY:
                    pset.add(added)
                pf = parcels.ParticleFile(out / f"{a.tag}_call{k}.parquet", outputdt=outputdt, mode="w")
                _rl.run_steps(pset, kernels, s1 - s0, output_file=pf)
                _rl.save_dump(pset, out / f"{a.tag}_s{s1}.npz")
            if a.ckpt_out:
                kio.write_checkpoint(pset, a.ckpt_out, overwrite=True)
    (out / f"{a.tag}_info.json").write_text(json.dumps({"calls": len(bounds) - 1, "bounds": bounds,
                                                         "wall_s": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
