"""Child process of the G4.2 cases (MERGE_SPEC v1.59 RR1, RR2 (4); tests/contract/gpu/test_g42_rerun.py, test_g42_rng.py). Asserts nothing.

  python gpu_g42_child.py --mode rerun --out DIR [--steps 72] [--permute 1]
  python gpu_g42_child.py --mode rng_restart --out DIR

rerun      : PARCELS_KELP_DEVICE = cuda (set by the parent): the W10 10k set created in the order of default_rng(20131001).permutation(10000)
             (--permute 1; file order with 0), executed for --steps steps of 1200 s in one call; writes states.npz: h_<col> (kelp_state by
             particle id) and d_<col> (the downloaded device columns by particle id) and info.json.
rng_restart: the GPU hash of (20131001, 0, id, 361, c) for ids 0..9999 and c in (0, 1, 16) in a fresh process (counter-based: no state); writes h.npy.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # tests/contract/gpu (_gpulib, _g42lib)
sys.path.insert(0, str(HERE.parents[1]))              # tests/contract (p2lib, p0lib)

import numpy as np  # noqa: E402

import parcels.gpu.cuda  # noqa: E402,F401  (DM7: the NumPy shim before any kernel compile)
import _g42lib as L  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["rerun", "rng_restart"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", type=int, default=72)
    ap.add_argument("--permute", type=int, default=1)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.mode == "rng_restart":
        import parcels.gpu.cuda.interfaces as ci
        ids = np.arange(10000, dtype=np.uint64)
        res = []
        for c in (0, 1, 16):
            keys = np.stack([np.full(10000, L.SEED, np.uint64), np.zeros(10000, np.uint64), ids, np.full(10000, 361, np.uint64),
                             np.full(10000, c, np.uint64)], axis=1)
            res.append(ci.rng_hash(np.ascontiguousarray(keys)))
        np.save(out / "h.npy", np.stack(res))
        (out / "info.json").write_text(json.dumps({"mode": a.mode}))
        return
    with tempfile.TemporaryDirectory() as tmp:
        r = L.run_set(L.permutation() if a.permute else None, [a.steps], tmp)
    arrays = {f"h_{k}": v for k, v in r["host"].items()}
    if r["device"] is not None:
        arrays.update({f"d_{k}": v for k, v in r["device"].items()})
    np.savez(out / "states.npz", **arrays)
    (out / "info.json").write_text(json.dumps({"mode": a.mode, "device": r["device_name"], "has_device_columns": r["device"] is not None}))


if __name__ == "__main__":
    main()
