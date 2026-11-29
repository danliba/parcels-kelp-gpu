"""GPU smoke test (D-108 (4)): device listing, float64 vector add, no-op launch timing with CUDA events."""
import json
import sys
import time

import numpy as np

import parcels.gpu.cuda  # noqa: F401  applies the NumPy 2.5 shim (D-110) before numba.cuda is imported

from numba import cuda

out = {"numpy": np.__version__, "row_stack_is_vstack": np.row_stack is np.vstack,
       "parcels_gpu_cuda_file": parcels.gpu.cuda.__file__}
print("cuda.is_available:", cuda.is_available())
cuda.detect()
dev = cuda.get_current_device()
cc = dev.compute_capability
ctx = cuda.current_context()
free, total = ctx.get_memory_info()
out["device"] = {"name": dev.name.decode() if isinstance(dev.name, bytes) else str(dev.name),
                 "cc": list(cc), "vram_total_mb": total / 2**20, "vram_free_mb": free / 2**20}
try:
    out["driver_version"] = cuda.cudadrv.driver.driver.get_version()
except Exception as e:  # noqa: BLE001
    out["driver_version"] = repr(e)
try:
    out["runtime_version"] = cuda.runtime.get_version()
except Exception as e:  # noqa: BLE001
    out["runtime_version"] = repr(e)


@cuda.jit
def vadd(a, b, c):
    i = cuda.grid(1)
    if i < c.size:
        c[i] = a[i] + b[i]


@cuda.jit
def noop():
    pass


n = 1 << 20
rng = np.random.default_rng(0)
a = rng.random(n)  # float64
b = rng.random(n)
t0 = time.perf_counter()
da, db = cuda.to_device(a), cuda.to_device(b)
dc = cuda.device_array_like(a)
tpb = 256
vadd[(n + tpb - 1) // tpb, tpb](da, db, dc)
cuda.synchronize()
t_first = time.perf_counter() - t0
c = dc.copy_to_host()
ref = a + b
out["vadd_f64"] = {"n": n, "dtype": str(c.dtype), "bit_identical": bool(np.array_equal(c, ref)),
                   "max_abs_diff": float(np.max(np.abs(c - ref))), "first_call_incl_jit_s": t_first}

noop[1, 1]()  # compile + warm
cuda.synchronize()
start, end = cuda.event(timing=True), cuda.event(timing=True)
times = []
for _ in range(200):
    start.record()
    noop[1, 1]()
    end.record()
    end.synchronize()
    times.append(cuda.event_elapsed_time(start, end))  # ms
times = np.array(times)
out["noop_launch_ms"] = {"n": len(times), "median": float(np.median(times)), "p95": float(np.percentile(times, 95)),
                         "min": float(times.min()), "max": float(times.max())}
print(json.dumps(out, indent=2))
ok = out["vadd_f64"]["bit_identical"]
sys.exit(0 if ok else 1)
