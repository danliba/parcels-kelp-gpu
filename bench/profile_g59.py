"""G5.9 profile tool (MERGE_SPEC v1.76 PW1, OPEN-104 (c) (i); P5-I2). Run with orchestra/bin/run python from the checkout root.

  run     one process per (layout, N): the BC13 probe (case2.py's probe worker, reused by import: layout, first N starts of the release
          file, all released at t = 0, 72 steps, M31 records 0-1, stop mode, output every 4 h async, fork_gpu, JIT warm by a discarded
          warm-up execute, BR3) under `lock.py machine --exclusive -- lock.py gpu --`; writes <json-dir>/g59_profile_<layout>_<N>.json.
  worker  (internal) the probe plus the profile measurements, in the one process.

JSON sections (all durations perf_counter or CUDA events, TM1 / TM2; no wall clock):
  timing      step-kernel CUDA-event time per step (sum of the non-compiled STEP_KERNEL launches of the step, `kelp_launch_stats`), execute
              time per step (the one execute / 72), host time per step outside kernels SB1 = execute per step - sum of kernel event
              times per step (this definition; case2.py's own sb1 field subtracts K3 setup and JIT as well and is kept under case2_worker).
  attributes  the step kernel's compiled attributes for the signature the run launched, from the production dispatcher
              (`parcels.gpu.cuda.interfaces.device_kernels()`, the KernelInfo of "_kelp_step_kernel", its `py_func` being the dispatcher):
              numba-cuda `dispatcher.get_regs_per_thread(sig)`, `get_local_mem_per_thread(sig)` (spill + stack, bytes per thread),
              `get_shared_mem_per_block(sig)`, `get_max_threads_per_block(sig)`, `get_const_mem_size(sig)`; the signature is the one overload
              with `dispatcher.overloads` (the launched one; all listed if several).
  occupancy   theoretical occupancy at block 128 from those and the device attributes (`occupancy`).
  ptx / f64   static float64 count n64 per particle-step from `dispatcher.inspect_asm(sig)` (`count_f64_ptx`) and the shares (`f64_shares`).
  bytes       bytes per particle-step estimate (`bytes_per_particle_step`).
  environment BR4 block (bench.env_block("fork_gpu")), fork commit and dirty flag.
"""
import argparse
import ast
import datetime
import inspect
import json
import math
import os
import re
import statistics
import subprocess
import sys
import threading
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

BLOCK = 128
STEP_KERNEL = "_kelp_step_kernel"

# float64 (FP64) units (lanes) per SM by compute capability: the CUDA C Programming Guide's throughput table (arithmetic instructions per
# clock cycle per SM for 64-bit floating-point add / mul / fma). Consumer cards (7.5, 8.6, 8.9, 12.0) are 2 per SM (1/64 of the 128 FP32 lanes).
F64_UNITS_PER_SM = {(5, 0): 4, (5, 2): 4, (5, 3): 4, (6, 0): 32, (6, 1): 4, (6, 2): 4, (7, 0): 32, (7, 2): 32, (7, 5): 2,
                    (8, 0): 32, (8, 6): 2, (8, 7): 2, (8, 9): 2, (9, 0): 64, (10, 0): 64, (12, 0): 2}
# occupancy limits by compute capability (CUDA occupancy calculator tables): max resident blocks per SM, register allocation unit (registers per
# warp), shared memory allocation granularity per block (bytes).
MAX_BLOCKS_PER_SM = {(5, 0): 32, (5, 2): 32, (6, 0): 32, (6, 1): 32, (7, 0): 32, (7, 5): 16, (8, 0): 32, (8, 6): 16, (8, 7): 16, (8, 9): 24,
                     (9, 0): 32, (10, 0): 32, (12, 0): 24}
REG_ALLOC_UNIT_PER_WARP = 256
SMEM_ALLOC_GRANULARITY = 128

# bytes per record read, stencil assumption (bytes_per_particle_step): RK4 = 4 stages; each stage interpolates u, v, w; each component reads a
# 2 x 2 x 2 corner stencil (trilinear on the C-grid) from each of the 2 bracketing records (linear in time), float32, no cache reuse
# between stages or particles (an upper bound on record reads; L1 / L2 reuse lowers the DRAM figure).
STENCIL = {"stages": 4, "components": 3, "corners": 8, "records": 2, "bytes": 4}


# ------------------------------------------------------------------------------------------------------------------ PTX counting
_F64_CLASSES = ("add", "sub", "mul", "fma", "div", "sqrt", "cvt", "setp")
_OTHER_F64 = ("neg", "abs", "min", "max", "rcp", "rsqrt", "selp", "testp", "copysign", "sin", "cos", "ex2", "lg2")


def count_f64_ptx(ptx: str) -> dict:
    """Count float64 PTX instructions in ``ptx`` by class, each textual instruction once (a loop body once, no trip counts; every function body
    present in the text counts once). Assumptions: an instruction is float64 if a ``.f64`` type suffix is in its opcode (``add.rn.f64``,
    ``setp.lt.f64``, ``cvt.rn.f64.s32`` and ``cvt.rn.f32.f64`` both count as cvt); ``mov`` / ``ld`` / ``st`` of f64 are not arithmetic and are
    not counted; ``neg``, ``abs``, ``min``, ``max``, ``rcp`` ... of f64 are counted in ``other`` (they are in n64); ``div.rn.f64`` and
    ``sqrt.rn.f64`` count as one instruction each (the hardware issues a longer sequence, so n64 is a lower bound for them); libdevice calls
    (``call ... __nv_<name>``) are counted once per call site as one instruction, listed by name, and counted as float64 when the name does not
    end in ``f`` (the float32 ``__nv_<name>f`` form) and is not an integer helper; a libdevice body present in the text is counted by its own
    instructions as well. Comments and directives are skipped; a ``@%p`` predicate prefix is stripped. Returns the classes, ``libdevice_calls``
    (name -> count), ``libdevice_f64`` and ``n64`` (the sum of every class and libdevice_f64)."""
    counts = {c: 0 for c in _F64_CLASSES}
    counts["other"] = 0
    calls: dict = {}
    int_helpers = ("__nv_ffs", "__nv_popc", "__nv_clz", "__nv_brev", "__nv_mul24", "__nv_umul24", "__nv_byte_perm", "__nv_sad", "__nv_usad",
                   "__nv_mulhi", "__nv_umulhi", "__nv_mul64hi", "__nv_umul64hi", "__nv_abs", "__nv_llabs", "__nv_min", "__nv_max",
                   "__nv_umin", "__nv_umax", "__nv_llmin", "__nv_llmax", "__nv_ullmin", "__nv_ullmax", "__nv_isnan", "__nv_isinf",
                   "__nv_isfinited", "__nv_signbitd", "__nv_float_as_int", "__nv_int_as_float", "__nv_double2hiint", "__nv_double2loint",
                   "__nv_hiloint2double", "__nv_double_as_longlong", "__nv_longlong_as_double", "__nv_double2int_rn")
    for raw in ptx.splitlines():
        line = raw.split("//", 1)[0].strip()
        if not line or line.startswith((".", "{", "}", "$L", "//")) or line.endswith(":"):
            continue
        line = re.sub(r"^@!?%\w+\s+", "", line)
        op = line.split(None, 1)[0].rstrip(";")
        if op in ("call", "call.uni"):
            m = re.search(r"(__nv_\w+)", line)
            if m:
                calls[m.group(1)] = calls.get(m.group(1), 0) + 1
            continue
        parts = op.split(".")
        if "f64" not in parts[1:]:
            continue
        head = parts[0]
        if head in _F64_CLASSES:
            counts[head] += 1
        elif head in _OTHER_F64:
            counts["other"] += 1
    lib_f64 = sum(c for n, c in calls.items() if not n.endswith("f") and not n.startswith(int_helpers))
    out = dict(counts)
    out["libdevice_calls"] = dict(sorted(calls.items()))
    out["libdevice_f64"] = int(lib_f64)
    out["n64"] = int(sum(counts.values()) + lib_f64)
    return out


# ------------------------------------------------------------------------------------------------------------------ arithmetic
def occupancy(regs: int, smem_block: int, dev: dict, block: int = BLOCK) -> dict:
    """Theoretical occupancy (active warps / maximum warps per SM) of a kernel with ``regs`` registers per thread and ``smem_block`` bytes of
    static shared memory per block at ``block`` threads, by the CUDA occupancy calculator's rules: warps per block = ceil(block / warp); registers
    allocated per warp rounded up to 256; blocks per SM = min(by registers, by shared memory, by threads, by the architectural block limit);
    the shared memory reserved by the driver per block (1 KB on 8.x) is not included. ``dev``: warp_size, max_threads_per_sm,
    regs_per_sm, smem_per_sm, max_blocks_per_sm, regs_per_block (0 = no cap)."""
    warp = dev["warp_size"]
    wpb = math.ceil(block / warp)
    regs_warp = math.ceil(max(regs, 1) * warp / REG_ALLOC_UNIT_PER_WARP) * REG_ALLOC_UNIT_PER_WARP
    by_regs = dev["regs_per_sm"] // (regs_warp * wpb)
    if dev.get("regs_per_block") and regs_warp * wpb > dev["regs_per_block"]:
        by_regs = 0
    smem = math.ceil(smem_block / SMEM_ALLOC_GRANULARITY) * SMEM_ALLOC_GRANULARITY if smem_block else 0
    by_smem = dev["smem_per_sm"] // smem if smem else dev["max_blocks_per_sm"]
    by_threads = dev["max_threads_per_sm"] // (wpb * warp)
    blocks = min(by_regs, by_smem, by_threads, dev["max_blocks_per_sm"])
    max_warps = dev["max_threads_per_sm"] // warp
    limits = {"registers": by_regs, "shared_memory": by_smem, "threads": by_threads, "block_limit": dev["max_blocks_per_sm"]}
    return {"block": block, "warps_per_block": wpb, "blocks_per_sm": int(blocks), "active_warps": int(blocks * wpb), "max_warps": int(max_warps),
            "occupancy": (blocks * wpb) / max_warps, "limiting": [k for k, v in limits.items() if v == blocks], "blocks_by": limits}


def r64(sm_count: int, units_per_sm: int, clock_mhz: float) -> float:
    """R64 = SMs x float64 units per SM x SM clock (float64 instructions per second, one per unit per cycle, an fma counted as one)."""
    return sm_count * units_per_sm * clock_mhz * 1e6


def f64_shares(n: int, n64: int, r64_ips: float, kernel_s_per_step: float, host_s_per_step: float) -> dict:
    """share_kernel lower bound = N * n64 / (R64 * kernel time per step); per-step share likewise over kernel + SB1 host time per step.
    A lower bound because n64 counts div / sqrt / libdevice calls as one instruction each and R64 is the peak rate."""
    work_s = n * n64 / r64_ips if r64_ips else None
    out = {"N": n, "n64": n64, "R64_instr_per_s": r64_ips, "f64_work_s_per_step_at_peak": work_s}
    out["share_kernel_lower_bound"] = work_s / kernel_s_per_step if work_s is not None and kernel_s_per_step else None
    tot = kernel_s_per_step + host_s_per_step
    out["share_per_step_lower_bound"] = work_s / tot if work_s is not None and tot > 0 else None
    return out


def written_args(py_func) -> dict:
    """Classify the kernel's arguments from its Python source (AST of the kernel body only): 'stored' = the argument appears as the base of a
    subscript assignment / augmented assignment (written directly); 'passed' = it is passed to a call (a device function may read and write
    it; counted as read and written in the upper estimate); 'loaded' = it appears as a subscript load."""
    src = inspect.getsource(py_func)
    fn = ast.parse(inspect.cleandoc(src) if src.startswith(" ") else src).body[0]
    args = [a.arg for a in fn.args.args]
    stored, loaded, passed = set(), set(), set()
    for node in ast.walk(fn):
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            tgts = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in tgts:
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Name):
                        stored.add(sub.value.id)
        elif isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) and isinstance(node.value, ast.Name):
            loaded.add(node.value.id)
        elif isinstance(node, ast.Call):
            for a in list(node.args) + [k.value for k in node.keywords]:
                if isinstance(a, ast.Name):
                    passed.add(a.id)
    return {a: {"stored": a in stored, "loaded": a in loaded, "passed": a in passed} for a in args}


def bytes_per_particle_step(arg_types: dict, roles: dict, soa_dtypes: dict, stencil: dict, wall_s_per_step: float, n: int, peak_bw: float) -> dict:
    """Bytes moved per particle-step. SoA columns: the 1-D array arguments of the launched signature whose name is a field of the particle SoA
    (``soa_dtypes``: name -> itemsize); lower = read-only args read once, direct stores written once, passed args excluded; upper = a passed
    argument counted as read and written. Record reads: STENCIL (stages x components x corners x records x bytes), no reuse. Implied bandwidth =
    (bytes per particle-step x N) / kernel time per step, against the card's peak (``peak_bw``, B/s)."""
    cols = []
    lo = hi = 0
    for name, size in soa_dtypes.items():
        r = roles.get(name)
        if r is None:
            continue
        rd = r["loaded"] or r["passed"]
        wr = r["stored"] or r["passed"]
        cols.append({"name": name, "itemsize": size, "read_direct": r["loaded"], "write_direct": r["stored"], "passed": r["passed"], "type": arg_types.get(name)})
        lo += size * (int(r["loaded"]) + int(r["stored"]))
        hi += size * (int(rd) + int(wr))
    rec = stencil["stages"] * stencil["components"] * stencil["corners"] * stencil["records"] * stencil["bytes"]
    out = {"columns": cols, "soa_bytes_lower": lo, "soa_bytes_upper": hi, "record_bytes_stencil_no_reuse": rec, "stencil": dict(stencil),
           "total_lower": lo + rec, "total_upper": hi + rec}
    if wall_s_per_step and n:
        out["implied_bandwidth_lower_B_s"] = (lo + rec) * n / wall_s_per_step
        out["implied_bandwidth_upper_B_s"] = (hi + rec) * n / wall_s_per_step
        if peak_bw:
            out["implied_fraction_of_peak_lower"] = out["implied_bandwidth_lower_B_s"] / peak_bw
            out["implied_fraction_of_peak_upper"] = out["implied_bandwidth_upper_B_s"] / peak_bw
    out["peak_bandwidth_B_s"] = peak_bw
    return out


# ------------------------------------------------------------------------------------------------------------------ the worker
UTIL_BUSY = 50.0


def select_clock_samples(samples):
    """Samples taken while the step kernel runs: utilization >= UTIL_BUSY percent; fallback utilization > 0, then all samples. Returns (samples, rule)."""
    busy = [s for s in samples if s["util_pct"] >= UTIL_BUSY]
    if busy:
        return busy, f"median of the samples with utilization >= {UTIL_BUSY:g} % (the step kernel running), every 0.3 s"
    some = [s for s in samples if s["util_pct"] > 0]
    if some:
        return some, f"FALLBACK: no sample with utilization >= {UTIL_BUSY:g} %; median of the samples with utilization > 0"
    return list(samples), "FALLBACK: no sample with utilization > 0; median of all samples (idle clock likely)"


def clock_suspect(median_mhz, max_mhz) -> bool:
    """True when the median SM clock is below half the maximum SM clock seen (an idle clock admitted) or missing."""
    return median_mhz is None or not max_mhz or median_mhz < 0.5 * max_mhz


def flag_share(x):
    """Annotate a share lower bound: > 1 is not a valid lower bound (n64 or the clock is wrong)."""
    return None if x is None else {"value": x, "valid": x <= 1.0}


def _smi_sampler(stop, samples):
    q = ["nvidia-smi", "--query-gpu=clocks.sm,clocks.max.sm,utilization.gpu", "--format=csv,noheader,nounits"]
    while not stop.is_set():
        try:
            out = subprocess.run(q, capture_output=True, text=True, timeout=10).stdout.strip().splitlines()[0]
            sm, mx, ut = (float(x) for x in out.split(","))
            samples.append({"t": time.perf_counter(), "sm_mhz": sm, "max_sm_mhz": mx, "util_pct": ut})
        except Exception:                                                                    # noqa: BLE001
            pass
        stop.wait(0.3)


def _device_info():
    from numba import cuda
    d = cuda.get_current_device()
    cc = tuple(d.compute_capability)

    def attr(name, default=None):
        try:
            return int(getattr(d, name))
        except Exception:                                                                    # noqa: BLE001
            return default
    info = {"name": d.name.decode() if isinstance(d.name, bytes) else str(d.name), "compute_capability": list(cc),
            "sm_count": attr("MULTIPROCESSOR_COUNT"), "warp_size": attr("WARP_SIZE", 32),
            "max_threads_per_sm": attr("MAX_THREADS_PER_MULTIPROCESSOR"), "regs_per_sm": attr("MAX_REGISTERS_PER_MULTIPROCESSOR"),
            "smem_per_sm": attr("MAX_SHARED_MEMORY_PER_MULTIPROCESSOR"), "regs_per_block": attr("MAX_REGISTERS_PER_BLOCK", 0),
            "max_blocks_per_sm": MAX_BLOCKS_PER_SM.get(cc), "clock_khz": attr("CLOCK_RATE"),
            "memory_clock_khz": attr("MEMORY_CLOCK_RATE"), "memory_bus_width_bits": attr("GLOBAL_MEMORY_BUS_WIDTH"),
            "f64_units_per_sm": F64_UNITS_PER_SM.get(cc)}
    bus, mclk = info["memory_bus_width_bits"], info["memory_clock_khz"]
    info["peak_bandwidth_B_s"] = 2.0 * mclk * 1e3 * bus / 8.0 if bus and mclk else None
    info["peak_bandwidth_source"] = ("2 x memory clock (CUDA device attribute MEMORY_CLOCK_RATE) x bus width / 8, the deviceQuery formula; "
                                     "the card's data-sheet figure is the cross-check")
    return info


def worker(a):
    import numpy as np
    import case2
    import parcels.kelp.run.interfaces as ri

    cap = {}
    real_state = ri.kelp_state

    def spy_state(pset):
        s = real_state(pset)
        cap["soa"] = s
        return s
    ri.kelp_state = spy_state
    samples, stop = [], threading.Event()
    th = threading.Thread(target=_smi_sampler, args=(stop, samples), daemon=True)
    th.start()
    t_w0 = time.perf_counter()
    res0 = case2.worker(a)
    t_w1 = time.perf_counter()
    stop.set()
    th.join(timeout=15)
    ri.kelp_state = real_state
    import parcels.gpu.cuda.interfaces as ci
    import parcels.gpu.device.interfaces as di  # noqa: F401
    from numba import cuda

    res = {"started_utc": res0["started_utc"], "layout": a.layout, "N": a.n, "N_run": res0["N_run"], "n_steps": res0["n_steps"],
           "case2_worker": res0}
    n_steps = res0["n_steps"]
    n = res0["N_run"]
    # ---- timing
    kt = res0["kernel_time"]
    kernel_total = kt["total_s"]
    exec_s = res0["execute_s"]
    res["timing"] = {
        "kernel_event_s_per_step_mean": kernel_total / n_steps, "kernel_event_s_per_step_median": kt["per_step_median_s"],
        "kernel_event_s_per_step_p95": kt["per_step_p95_s"], "kernel_event_s_per_step_max": kt["per_step_max_s"],
        "kernel_event_total_s": kernel_total, "execute_s": exec_s, "execute_s_per_step": exec_s / n_steps,
        "host_outside_kernels_s_per_step_SB1": (exec_s - kernel_total) / n_steps,
        "sb1_definition": "execute per step - sum of CUDA-event step-kernel times per step (the execute includes first-record loads, output "
                          "writes and any residual JIT; none is subtracted)",
        "jit_s_in_execute": float(sum(res0.get("jit_s", {}).values())),
        "kernel_launches_counted": "STEP_KERNEL launches with step_i >= 0 and compiled False (case2.py's rule)"}
    # ---- attributes, ptx
    info = next(k for k in ci.device_kernels() if k.name == STEP_KERNEL)
    disp = info.py_func
    sigs = list(disp.overloads.keys())
    dev = _device_info()
    res["device"] = dev
    attrs = []
    for sg in sigs:
        row = {"signature_args": [str(t) for t in sg],
               "api": {"regs_per_thread": "dispatcher.get_regs_per_thread(sig)", "local_mem_per_thread_bytes": "dispatcher.get_local_mem_per_thread(sig)",
                       "shared_mem_per_block_bytes": "dispatcher.get_shared_mem_per_block(sig)",
                       "max_threads_per_block": "dispatcher.get_max_threads_per_block(sig)", "const_mem_bytes": "dispatcher.get_const_mem_size(sig)",
                       "ptx": "dispatcher.inspect_asm(sig)"}}
        for key, fn in (("regs_per_thread", "get_regs_per_thread"), ("local_mem_per_thread_bytes", "get_local_mem_per_thread"),
                        ("shared_mem_per_block_bytes", "get_shared_mem_per_block"), ("max_threads_per_block", "get_max_threads_per_block"),
                        ("const_mem_bytes", "get_const_mem_size")):
            try:
                row[key] = int(getattr(disp, fn)(types.SimpleNamespace(args=sg)))   # numba-cuda reads signature.args
            except Exception as exc:                                                         # noqa: BLE001
                row[key] = None
                row[key + "_error"] = f"{type(exc).__name__}: {exc}"
        try:
            ptx = disp.inspect_asm(sg)
            ptx = ptx if isinstance(ptx, str) else next(iter(ptx.values()))
            row["ptx_chars"] = len(ptx)
            row["f64"] = count_f64_ptx(ptx)
            (Path(a.out_dir) / "step_kernel.ptx").write_text(ptx)
        except Exception as exc:                                                             # noqa: BLE001
            row["f64"] = None
            row["ptx_error"] = f"{type(exc).__name__}: {exc}"
        if row.get("regs_per_thread") is not None and all(dev.get(k) for k in ("max_threads_per_sm", "regs_per_sm", "smem_per_sm", "max_blocks_per_sm")):
            row["occupancy_block128"] = occupancy(row["regs_per_thread"], row.get("shared_mem_per_block_bytes") or 0, dev)
        attrs.append(row)
    res["step_kernel_attributes"] = attrs
    res["step_kernel_overloads"] = len(sigs)
    launched = attrs[-1] if attrs else {}
    # ---- f64 share
    clocks, rule = select_clock_samples(samples)
    sm_clock = statistics.median(s["sm_mhz"] for s in clocks) if clocks else None
    max_clock = max((s["max_sm_mhz"] for s in samples), default=None)
    max_seen = max((s["sm_mhz"] for s in samples), default=None)
    suspect = clock_suspect(sm_clock, max_seen)
    res["nvidia_smi_clock_samples"] = {"n": len(samples), "n_busy_util_ge_50": len([s for s in samples if s["util_pct"] >= UTIL_BUSY]),
                                       "n_with_util": len([s for s in samples if s["util_pct"] > 0]), "n_used": len(clocks),
                                       "sm_mhz_median_used": sm_clock, "sm_mhz_min": min((s["sm_mhz"] for s in clocks), default=None),
                                       "sm_mhz_max_used": max((s["sm_mhz"] for s in clocks), default=None), "sm_mhz_max_seen_any_sample": max_seen,
                                       "max_sm_mhz_reported_by_smi": max_clock, "suspect": suspect, "rule": rule,
                                       "suspect_rule": "suspect when the median used is below half the maximum SM clock seen (or none)"}
    f64 = launched.get("f64")
    if f64 and dev["sm_count"] and dev["f64_units_per_sm"] and sm_clock:
        k_s = kernel_total / n_steps
        h_s = (exec_s - kernel_total) / n_steps
        n_live = res0.get("n_alive") or n
        res["float64_share"] = {
            "counting": "static PTX count of the whole kernel text, each instruction once (loop bodies once, both branch sides, no trip counts); "
                        "div / sqrt / libdevice calls one instruction each: n64 and so the shares are lower bounds; R64 at the median SM clock",
            "f64_units_per_sm_table": {f"{k[0]}.{k[1]}": v for k, v in F64_UNITS_PER_SM.items()},
            "n64": f64["n64"], "classes": {k: f64[k] for k in list(_F64_CLASSES) + ["other", "libdevice_f64"]},
            "libdevice_calls": f64["libdevice_calls"],
            "at_median_clock": f64_shares(n, f64["n64"], r64(dev["sm_count"], dev["f64_units_per_sm"], sm_clock), k_s, h_s),
            "at_max_clock": f64_shares(n, f64["n64"], r64(dev["sm_count"], dev["f64_units_per_sm"], max_clock), k_s, h_s) if max_clock else None,
            "at_median_clock_N_evaluated_at_end": f64_shares(n_live, f64["n64"], r64(dev["sm_count"], dev["f64_units_per_sm"], sm_clock), k_s, h_s),
            "sm_clock_mhz_used": sm_clock, "sm_clock_suspect": suspect, "max_sm_clock_mhz_used_for_at_max_clock": max_clock,
            "share_lower_bounds_flagged": {
                "at_median_clock_kernel": flag_share(f64_shares(n, f64["n64"], r64(dev["sm_count"], dev["f64_units_per_sm"], sm_clock), k_s, h_s)["share_kernel_lower_bound"]),
                "at_median_clock_per_step": flag_share(f64_shares(n, f64["n64"], r64(dev["sm_count"], dev["f64_units_per_sm"], sm_clock), k_s, h_s)["share_per_step_lower_bound"]),
                "note": "a share lower bound > 1 is invalid (valid false): the static n64 / peak-rate model overshoots, read it as 'f64-bound at the model's peak'"}}
    else:
        res["float64_share"] = "not computed: " + ("no PTX count" if not f64 else "device attribute or clock missing")
    # ---- bytes
    soa = cap.get("soa")
    soa_sizes = {}
    if soa is not None:
        for k, v in vars(soa).items():
            if isinstance(v, np.ndarray) and v.ndim == 1:
                soa_sizes[k] = int(v.dtype.itemsize)
    try:
        roles = written_args(disp.py_func)
        res["kernel_arg_roles"] = roles
        arg_names = list(roles)
        arg_types = {nm: str(t) for nm, t in zip(arg_names, sigs[-1])} if sigs else {}
        res["kernel_args"] = arg_types
        res["bytes_per_particle_step"] = bytes_per_particle_step(arg_types, roles, soa_sizes, STENCIL, kernel_total / n_steps, n,
                                                                  dev["peak_bandwidth_B_s"])
        res["bytes_per_particle_step"]["soa_dtype_source"] = "np.ndarray fields of kelp_state(pset) (the particle SoA of the run), matched by name to the kernel's argument names"
        res["bytes_per_particle_step"]["soa_fields_seen"] = soa_sizes
    except Exception as exc:                                                                 # noqa: BLE001
        res["bytes_per_particle_step"] = f"not computed: {type(exc).__name__}: {exc}"
    res["listed_not_evaluated_fraction"] = {
        "launch_stats": "not available (a launch tuple carries n_threads, not the evaluated count)",
        "end_of_run_kelp_state": res0.get("listed_not_evaluated_fraction")}
    res["worker_wall_s"] = t_w1 - t_w0
    res["worker_cuda_runtime_ok"] = bool(cuda.is_available())
    return res


# ------------------------------------------------------------------------------------------------------------------ the driver
def _case2_args(a, probe=True):
    return argparse.Namespace(build="gpu", layout=a.layout, n=a.n, release_file=a.release_file, out_dir=a.out_dir, days=1, probe=probe,
                              cold_read=False, bc9=False, wall_limit_s=a.wall_limit_s, jit_cache="default", output_mode="async",
                              json_dir=a.json_dir, tag="", gate_1m_json=None)


def worker_command(a, out_dir, repo=None):
    """case2.worker_command with the script swapped for this tool's worker (locks: machine exclusive, then gpu)."""
    import case2
    repo = Path(repo) if repo else REPO
    cmd = case2.worker_command(_case2_args(a), out_dir, repo=repo)
    i = cmd.index(str(repo / "bench" / "case2.py"))
    cmd[i] = str(repo / "bench" / "profile_g59.py")
    return cmd


def run(a):
    import case2
    import bench
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    Path(a.json_dir).mkdir(parents=True, exist_ok=True)
    jp = Path(a.json_dir) / f"g59_profile_{a.layout}_{a.n}.json"
    wj = out_dir / "worker.json"
    if wj.exists():
        wj.unlink()
    ca = _case2_args(a)
    cmd = worker_command(a, out_dir)
    env = case2._launch_env(ca, out_dir)
    smi_before = case2.nvidia_smi_state()
    t0 = time.perf_counter()
    with open(out_dir / "run.log", "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=REPO, env=env, start_new_session=True)
        rc = proc.wait()
    total = time.perf_counter() - t0
    smi_after = case2.nvidia_smi_state()
    worker_res = json.load(open(wj)) if wj.exists() else {}
    status = "ok" if rc == 0 and worker_res else ("timeout_or_killed" if rc in (124, -9, 137) else "error")
    out = {"tool": "bench/profile_g59.py", "purpose": "G5.9 profile (MERGE_SPEC v1.76 PW1)", "bench_commit": case2.sh(["git", "rev-parse", "HEAD"], cwd=REPO),
           "bench_dirty": bool(case2.sh(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO)),
           "configuration": "BC13 probe: layout %s, first %d starts of the release file, all released at t = 0, 72 steps, M31 records 0-1, stop mode, "
                            "output every 4 h async, fork_gpu, discarded warm-up execute (JIT warm), BR3" % (a.layout, a.n),
           "layout": a.layout, "N": a.n, "release_file": a.release_file, "release_file_sha256": case2.sha256_file(a.release_file),
           "status": status, "exit_code": rc, "wall_total_s": total, "profile": worker_res, "gpu_before": smi_before, "gpu_after": smi_after,
           "environment": bench.env_block("fork_gpu"),
           "env": {k: env.get(k) for k in ("PARCELS_KELP_DEVICE", "PARCELS_KELP_CAPACITY", "PARCELS_KELP_OUTPUT_MODE", "NUMBA_CACHE_DIR")},
           "run_dir": str(out_dir), "log": str(out_dir / "run.log")}
    json.dump(out, open(jp, "w"), indent=1, default=str)
    print(f"[g59] layout {a.layout} N={a.n}: {status} rc={rc} -> {jp}")
    return 0 if status == "ok" else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--layout", required=True, choices=("a", "b"))
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--release-file", required=True, help="the BC5 release file of this layout (>= N starts; the first N are used)")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--json-dir", required=True)
    p.add_argument("--wall-limit-s", type=float, default=7200.0)
    p = sub.add_parser("worker")                                 # the flags case2.worker_command passes
    p.add_argument("--build", required=True)
    p.add_argument("--layout", required=True)
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--release-file", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--days", type=int, default=1)
    p.add_argument("--probe", action="store_true")
    p.add_argument("--cold-read", action="store_true")
    p.add_argument("--no-bc9", dest="bc9", action="store_false")
    a = ap.parse_args()
    if a.cmd == "run":
        sys.exit(run(a))
    res = worker(a)
    json.dump(res, open(Path(a.out_dir) / "worker.json", "w"), indent=1, default=str)
    print("EXECUTE_S", res["timing"]["execute_s"])


if __name__ == "__main__":
    main()
