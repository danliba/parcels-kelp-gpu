"""G4.3 ptx_scan (tolerances.yaml P4.G4.3 ptx_scan; MERGE_SPEC v1.48 FK9, FK11 (1), (2), (4), v1.52 RG3, RG7, v1.17 M2, M4). Exact: count of findings 0.

(1) FK9 / FK11 (1): for every (kernel, signature) of device_kernels(), compile_scan_twin(name, signature) returns PTX whose floating-point instructions are all on
    FK9's allowed list (the scan is _g43lib.ptx_forbidden; forbidden: fma, mad, .approx, rcp, rsqrt, ex2, lg2, min / max .f64, add / sub / mul / div / sqrt without .rn, any .f32 /
    .f16 arithmetic, every conversion to .f32, .ftz). The numbers of kernels and signatures scanned are recorded.
(2) FK11 (2): the production build's LLVM IR (the dispatcher's inspect_llvm, before linking) has no fast / contract / afn / reassoc flag, no llvm.fma / llvm.fmuladd, no __nv_fast_*
    or float32 math call, and only the libdevice symbols of FK11 (2)'s set.
(3) RG3 / RG7: the RNG kernels are among device_kernels(); the PTX of a hash kernel has no shr.s64 and no floating-point arithmetic before the first cvt.rn.f64.u64.
(4) FK11 (4): scratch kernels with a plain a * b + c, a float32 cast and fastmath=True are each reported (and a kernel written with the FK10 helpers is not), so the scan
    can fail. The typed-IR part of RG3 (inspect_types of the CPU / device hash) is not tested here.

ONE EXCEPTION to (1), for the biology kernels only (MERGE_SPEC v1.99 MB3, BS8 (4); D-291 P3; D-293, human 2026-12-26: a logged frozen-test change): a kernel
whose Python function is DEFINED in the biology device package (module parcels.gpu.cuda.bio.*) may hold the one conversion form `cvt.rn.f32.f64` (the store
bio_temperature = float32(T)); no other modifier (.ftz, .sat, another rounding) and no other finding. The kernel is selected by its defining module, never by its
name. Every other kernel, the production step kernel included, keeps zero findings of any kind. The scope is tested in ../biogpu/test_g65_kernel.py.
"""
import importlib
import re

import numpy as np
import pytest

import parcels.gpu.cuda.interfaces as ci
import _g43lib as S

BIO_DEVICE_PACKAGE = "parcels.gpu.cuda.bio."
BIO_ALLOWED_CVT = re.compile(r"^cvt\.rn\.f32\.f64 \(line \d+\)$")       # as ALLOWED_CVT of ../biogpu/test_g65_kernel.py


def defining_module(info) -> str:
    """The module that defines the kernel of a KernelInfo (py_func: the plain function or its Numba dispatcher, FK11)."""
    f = info.py_func
    return getattr(f, "py_func", f).__module__


def is_biology_kernel(info) -> bool:
    return defining_module(info).startswith(BIO_DEVICE_PACKAGE)


def scoped_findings(info, ptx: str) -> list[str]:
    """FK9 / FK11 (1) findings of the PTX of kernel `info`; MB3's one conversion form is removed for a biology kernel only (D-293)."""
    bad = S.ptx_forbidden(ptx)
    if is_biology_kernel(info):
        bad = [b for b in bad if not BIO_ALLOWED_CVT.match(b)]
    return bad


def _pairs():
    out = []
    for k in ci.device_kernels():
        assert k.signatures, f"kernel {k.name} lists no signature"
        for sig in k.signatures:
            out.append((k, sig))
    return out


def _dispatcher(info):
    f = info.py_func
    if hasattr(f, "inspect_llvm"):
        return f
    mod = importlib.import_module(getattr(f, "__module__", "parcels.gpu.cuda._step"))
    d = getattr(mod, info.name, None)
    return d if hasattr(d, "inspect_llvm") else None


def _ir(disp, sig):
    def get():
        r = disp.inspect_llvm(sig)
        return "\n".join(r.values()) if isinstance(r, dict) else r
    try:
        return get()
    except (KeyError, ValueError, TypeError):
        disp.compile(sig)
        return get()


def test_fk9_fk11_1_scan_twin_ptx_of_every_kernel_and_signature_has_only_allowed_float_instructions(record_property):
    pairs = _pairs()
    assert pairs, "device_kernels() lists no kernel"
    findings = {}
    n_fp = 0
    for k, sig in pairs:
        ptx = ci.compile_scan_twin(k.name, sig)
        assert isinstance(ptx, str) and len(ptx) > 100, f"{k.name}: no PTX text"
        n_fp += len(S.ptx_fp_mnemonics(ptx))
        bad = scoped_findings(k, ptx)
        if bad:
            findings[f"{k.name} {sig}"] = bad[:5]
    step = [k for k, _ in pairs if k.name == "_kelp_step_kernel"]
    assert step and not any(is_biology_kernel(k) for k in step), "the production step kernel is listed and gets no exception (D-293)"
    record_property("biology_kernels_with_the_cvt_exception", sorted({k.name for k, _ in pairs if is_biology_kernel(k)}))
    record_property("n_kernels", len({k.name for k, _ in pairs}))
    record_property("n_signatures", len(pairs))
    record_property("n_floating_point_instructions_read", n_fp)
    record_property("kernels", sorted({k.name for k, _ in pairs}))
    assert n_fp > 0, "a scan that reads no floating-point instruction proves nothing"
    assert not findings, findings


def test_fk11_1_compile_scan_twin_refuses_an_unlisted_kernel():
    ks = ci.device_kernels()
    assert ks
    with pytest.raises(ValueError):
        ci.compile_scan_twin("_no_such_kernel", ks[0].signatures[0])
    with pytest.raises(ValueError):
        ci.compile_scan_twin(ks[0].name, "not a listed signature")


def test_fk11_2_production_llvm_ir_has_no_fast_flags_no_fma_and_only_approved_libdevice_symbols(record_property):
    findings = {}
    n = 0
    for k, sig in _pairs():
        disp = _dispatcher(k)
        assert disp is not None, f"{k.name}: no dispatcher with inspect_llvm (the production build must be inspectable, FK11 (2))"
        ir = _ir(disp, sig)
        n += 1
        bad = S.ir_findings(ir)
        if bad:
            findings[f"{k.name} {sig}"] = bad[:5]
    record_property("n_ir_scanned", n)
    assert n > 0
    assert not findings, findings


def test_rg3_rg7_the_rng_kernels_are_listed_and_the_hash_ptx_is_logical_and_float_free_before_the_conversions(record_property):
    rng = [(k, s) for k, s in _pairs() if "rng" in k.name.lower() or "hash" in k.name.lower() or "normal" in k.name.lower() or "uniform" in k.name.lower()]
    assert rng, "no RNG kernel among device_kernels() (RG7)"
    problems = {}
    for k, sig in rng:
        ptx = ci.compile_scan_twin(k.name, sig)
        bad = S.hash_kernel_problems(ptx)
        if bad:
            problems[f"{k.name} {sig}"] = bad[:5]
    record_property("rng_kernels", sorted({k.name for k, _ in rng}))
    assert not problems, problems
    hashers = [(k, s) for k, s in rng if "hash" in k.name.lower()]
    assert hashers, "a kernel whose name contains 'hash' is expected (RG1: one thread per key tuple)"


# ------------------------------------------------------------------------------------------------- FK11 (4): the scan can fail
def _scratch():
    from numba import cuda, float32, float64
    from numba.cuda import libdevice
    import math

    def plain(out, a, b, c):
        i = cuda.grid(1)
        if i < out.size:
            out[i] = a[i] * b[i] + c[i]

    def helpers(out, a, b, c):
        i = cuda.grid(1)
        if i < out.size:
            out[i] = libdevice.dadd_rn(libdevice.dmul_rn(a[i], b[i]), c[i])

    def narrow(out32, a):
        i = cuda.grid(1)
        if i < out32.size:
            out32[i] = np.float32(a[i])

    def cos32(out32, a):
        i = cuda.grid(1)
        if i < out32.size:
            out32[i] = math.cos(np.float32(a[i]))

    sig4 = (float64[:], float64[:], float64[:], float64[:])
    return cuda, float32, float64, plain, helpers, narrow, cos32, sig4


def test_fk11_4_self_test_a_plain_multiply_add_is_reported_and_the_helper_form_is_not():
    assert ci.device_kernels(), "the self-test is read together with the build's own scan (FK11 (4))"
    cuda, float32, float64, plain, helpers, narrow, cos32, sig4 = _scratch()
    ptx_plain, _ = cuda.compile_ptx(plain, sig4, fastmath=False)
    ptx_help, _ = cuda.compile_ptx(helpers, sig4, fastmath=False)
    bad = S.ptx_forbidden(ptx_plain)
    assert bad and any("fma" in b or b.startswith(("mul.f64", "add.f64")) for b in bad), f"a plain a * b + c must be reported: {bad}"
    assert not S.ptx_forbidden(ptx_help), f"the FK10 helper form must not be reported: {S.ptx_forbidden(ptx_help)}"


def test_fk11_4_self_test_a_float32_cast_and_a_float32_math_call_are_reported():
    assert ci.device_kernels()
    cuda, float32, float64, plain, helpers, narrow, cos32, sig4 = _scratch()
    ptx_n, _ = cuda.compile_ptx(narrow, (float32[:], float64[:]), fastmath=False)
    ptx_c, _ = cuda.compile_ptx(cos32, (float32[:], float64[:]), fastmath=False)
    assert S.ptx_forbidden(ptx_n), "a float64 -> float32 conversion must be reported (cvt.rn.f32.f64)"
    assert S.ptx_forbidden(ptx_c), "a float32 math call must be reported"


def test_fk11_4_self_test_fastmath_true_is_reported_by_the_ir_scan():
    """OPEN-75, D-142 (MERGE_SPEC FK11 (2) note): on numba-cuda 0.30.4 fastmath=True leaves no flag in float64 IR; a float32 math.cos becomes a
    fast libdevice call (__nv_fast_cosf), which the IR scan reports."""
    assert ci.device_kernels()
    cuda, float32, float64, plain, helpers, narrow, cos32, sig4 = _scratch()
    sig32 = (float32[:], float64[:])
    k = cuda.jit(sig32, fastmath=True, lto=False)(cos32)
    ir = k.inspect_llvm(k.signatures[0])
    ir = "\n".join(ir.values()) if isinstance(ir, dict) else ir
    assert "__nv_fast_cosf" in ir, "the planted fastmath=True float32 cos must show the fast libdevice call"
    bad = S.ir_findings(ir)
    assert bad and any("__nv_fast" in b or "fast" in b or "contract" in b or "fma" in b for b in bad), f"fastmath=True planted must be reported: {bad[:3]}"
    k2 = cuda.jit(sig4, fastmath=False, lto=False)(helpers)
    ir2 = k2.inspect_llvm(k2.signatures[0])
    ir2 = "\n".join(ir2.values()) if isinstance(ir2, dict) else ir2
    assert not [b for b in S.ir_findings(ir2) if "fast" in b], "fastmath=False with the helpers must carry no fast flag"
