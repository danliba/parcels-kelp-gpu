"""Child of the G4.5 JIT tests (MERGE_SPEC v1.55 SU1-SU3, TM2; tolerances P4.G4.5 jit_reported). One fresh process: W10, the 10 first release points (p2lib's
release set), one step (dt 1200 s) on the GPU build, with NUMBA_CACHE_DIR as set by the parent (empty = cold, the same directory again = warm).
Writes one JSON (--out): `import parcels` time (perf_counter, SU3), the execute time, kelp_launch_stats' jit_s per "kernel:signature", the number of launches, the
number of compiled launches. It asserts nothing.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                  # _gpulib
sys.path.insert(0, str(HERE.parent.parent))           # tests/contract

t0 = time.perf_counter()
import parcels  # noqa: E402,F401
import_parcels_s = time.perf_counter() - t0

import numpy as np  # noqa: E402

import parcels.gpu.cuda  # noqa: E402,F401  (DM7 shim)

import _gpulib as G  # noqa: E402
import p2lib  # noqa: E402
import parcels.gpu.device.interfaces as di  # noqa: E402
import parcels.kelp.run.interfaces as ri  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rel = p2lib.release_set()[:10]
    fs = p2lib.make_fieldset()
    pset = p2lib.make_pset(fs, rel[:, 0], rel[:, 1], rel[:, 2])
    out = {"import_parcels_s": import_parcels_s}
    with tempfile.TemporaryDirectory() as tmp:
        with G.gpu_run_env(tmp, capacity=1000):
            out["device"] = G.device_name_of_run()
            t1 = time.perf_counter()
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.DT, verbose_progress=False)
            out["execute_s"] = time.perf_counter() - t1
            st = di.kelp_launch_stats(pset)
            out["jit_s"] = {str(k): float(v) for k, v in st.jit_s.items()}
            out["n_launches"] = len(st.launches)
            out["n_compiled_launches"] = sum(1 for ln in st.launches if ln[5])
            out["launch_names"] = sorted({ln[0] for ln in st.launches})
    Path(a.out).write_text(json.dumps(out))


if __name__ == "__main__":
    main()
