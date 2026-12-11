"""Process driver of the built-in lifetime tests (P5b G3.1b cpu_restart, G4.2d gpu_identity / cpu_gpu_bookkeeping / gpu_restart; MERGE_SPEC v1.79 BL7,
BL10; v1.34 CK13). Runs whole scenarios or one segment of one scenario in ONE process (CK13 "new process"), through orchestra/bin/run (never check.py, MP3).
The build is the one PARCELS_KELP_DEVICE names in the environment the parent gives (unset or "cpu": the CPU build; "cuda": the GPU build). It asserts nothing:
it pickles the observations (runloop/_bl.py run_plan records) and the tests compare them.

  bl_driver.py --out DIR --mode {builtin,reference} --scenarios A B ...            whole unbroken runs; DIR/result.pkl = {name: {"records", "error"}}
  bl_driver.py --out DIR --mode M --scenarios A --to-b B --ckpt-out PATH          the first segment: run to boundary B, write the checkpoint, stop
  bl_driver.py --out DIR --mode M --scenarios A --ckpt-in PATH --from-b B         resume (a new process; PARCELS_KELP_CONFIG names a config WITHOUT lifetime_s:
                                                                                   the saved value must be used, CK7 / BL7) and run to the end of the scenario
Files: DIR/result.pkl, DIR/info.json (wall time per scenario), the output files of every call under DIR/out_<tag>/.
"""
import argparse
import json
import pickle
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # tests/contract/runloop (_rl, _bl)
sys.path.insert(0, str(HERE.parents[1]))              # tests/contract (p2lib, p0lib)

import os  # noqa: E402

if os.environ.get("PARCELS_KELP_DEVICE") == "cuda":
    import parcels.gpu.cuda  # noqa: E402,F401  (DM7: the NumPy shim before any kernel compile; the GPU build only, the CPU build never imports it, CX3)

import _bl  # noqa: E402
import _rl  # noqa: E402
import p2lib  # noqa: E402
import parcels.kelp.io.interfaces as kio  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", required=True, choices=["builtin", "reference"])
    ap.add_argument("--scenarios", nargs="+", required=True)
    ap.add_argument("--from-b", type=int, default=0)
    ap.add_argument("--to-b", type=int)
    ap.add_argument("--ckpt-in")
    ap.add_argument("--ckpt-out")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    kio.resolve_capacity(1, {})                        # fail fast on the stubs instead of after minutes of stepping
    fs = p2lib.make_fieldset()
    result, wall = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in a.scenarios:
            t0 = time.time()
            sc = _bl.scenario(name)
            if a.ckpt_in:
                # the resume: the config names a file WITHOUT lifetime_s, so the saved value is the only source of it (BL7)
                with _bl.run_env_of(tmp, sc, a.mode, with_key=False):
                    pset = kio.resume_from_checkpoint(fs, _bl.pclass_of(a.mode), a.ckpt_in)
                    added = _bl.build_added(fs, sc, a.mode)
                    res = _bl.run_plan(pset, added, sc, a.mode, out, b_from=a.from_b, tag=f"{name}_{a.mode}_resumed")
            elif a.ckpt_out:
                with _bl.run_env_of(tmp, sc, a.mode):
                    pset = _bl.build_set(fs, sc, a.mode)
                    added = _bl.build_added(fs, sc, a.mode)
                    res = _bl.run_plan(pset, added, sc, a.mode, out, b_to=a.to_b, tag=f"{name}_{a.mode}_first", ckpt_at=a.to_b, ckpt_path=a.ckpt_out)
            else:
                res = _bl.run_scenario(fs, sc, a.mode, out)
                res.pop("pset", None)
            result[name] = res
            wall[name] = round(time.time() - t0, 1)
    with open(out / "result.pkl", "wb") as f:
        pickle.dump(result, f)
    (out / "info.json").write_text(json.dumps({"wall_s": wall}))


if __name__ == "__main__":
    main()
