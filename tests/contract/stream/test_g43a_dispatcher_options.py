"""P5a G4.3a dispatcher_options (tolerances.yaml P5a.G4.3a dispatcher_options; MERGE_SPEC v1.77 AC1, v1.67 MM1, P4-AUDIT I1-1). Exact: count of findings 0.

(1) every dispatcher of device_kernels() has targetoptions["fastmath"] is False (the object False; the production dispatcher is `py_func` itself if it is a
    dispatcher, else the attribute `name` of the Python function's module, as the KernelInfo docstring says), and every kernel has a production dispatcher;
(2) the check itself: a scratch registry entry (a scratch dispatcher compiled with fastmath=True) is reported BY NAME, a scratch entry with fastmath=False is not;
(3) compile_scan_twin uses the production dispatcher's targetoptions, not a literal fastmath=False (AC1: "a fastmath change shows in the twin PTX too"). Fastmath on
    float64-only kernels is invisible in their PTX (I1-1), so the twin's compile is observed instead: for the first real kernel and its first signature the production
    dispatcher's targetoptions["fastmath"] is set to True for the block (restored after), compile_scan_twin is called, and every `fastmath` keyword that reaches
    `numba.cuda.jit` / `numba.cuda.compile_ptx` (the two ways a twin is compiled; the `device=True` helpers of a twin are not the kernel and are not judged; _streamlib.observe_compile_options) must be True; with the dispatcher's own value
    (False) every one must be False (the control). A twin whose compile is not seen through either function fails the test (the observation is impossible).
    Whether a scratch registry entry can be twin-compiled is not in the contract (Phase 4's twin builder is a function of the kernel's own module), so the twin test
    uses a real kernel.
No kernel is launched. The scratch dispatchers are compiled (no context is needed to build PTX).
"""
from numba import cuda

import parcels.gpu.cuda.interfaces as ci
import _streamlib as S

SIG = "void(float32[:], float32[:])"


def _divide(a, b):
    i = cuda.grid(1)
    if i < a.size:
        a[i] = a[i] / b[i]


def _scratch_kernel(name: str, fastmath: bool):
    disp = cuda.jit(SIG, fastmath=fastmath, lto=False, cache=False)(_divide)
    return ci.KernelInfo(name=name, py_func=disp, signatures=(SIG,))


def test_the_tolerance_entry_is_exact_and_counts_findings():
    e = S.tol("P5a", "G4.3a", "dispatcher_options")
    assert not S.exact_entry_problems(e), S.exact_entry_problems(e)


def test_mm1_ac1_every_production_dispatcher_has_fastmath_false(record_property):
    kernels = ci.device_kernels()
    assert len(kernels) > 0, "device_kernels() lists no kernel"
    findings = S.option_findings(kernels)
    record_property("n_kernels", len(kernels))
    record_property("kernels", sorted(k.name for k in kernels))
    record_property("n_findings", len(findings))
    assert not findings, findings


def test_a_scratch_registry_entry_with_fastmath_true_is_reported_by_name_and_one_with_false_is_not():
    assert ci.device_kernels(), "the real registry is listed first"
    bad, good = _scratch_kernel("scratch_fastmath_true", True), _scratch_kernel("scratch_fastmath_false", False)
    assert bad.py_func.targetoptions["fastmath"] is True and good.py_func.targetoptions["fastmath"] is False, "the scratch dispatchers carry their options"
    assert S.option_findings([good]) == []
    found = S.option_findings(list(ci.device_kernels()) + [bad, good])
    assert [f.split(":")[0] for f in found] == ["scratch_fastmath_true"], found


def test_ac1_compile_scan_twin_compiles_with_the_production_dispatchers_options(record_property):
    kernels = ci.device_kernels()
    assert kernels, "the real registry is listed first"
    k = kernels[0]
    disp = S.production_dispatcher(k)
    assert disp is not None, f"{k.name}: no production dispatcher"
    sig = k.signatures[0]
    with S.observe_compile_options() as own:
        ci.compile_scan_twin(k.name, sig)
    with S.dispatcher_fastmath(disp, True):
        with S.observe_compile_options() as flipped:
            ci.compile_scan_twin(k.name, sig)
    record_property("kernel", k.name)
    record_property("compile_calls_with_the_dispatchers_own_options", [list(c) for c in own])
    record_property("compile_calls_with_fastmath_set_true", [list(c) for c in flipped])
    seen = [c for c in flipped if c[1] != "<absent>" and not c[2]]            # the kernel's own compile; the twin's device-function helpers are not the dispatcher
    assert seen, f"no numba.cuda.jit / compile_ptx call with a fastmath keyword was seen while compiling the twin of {k.name}: {flipped}"
    assert all(v is True for _, v, _d in seen), (f"the twin of {k.name} was compiled with fastmath {[v for _, v, _d in seen]} although the production dispatcher's "
                                             f"targetoptions['fastmath'] was True: the twin does not use the dispatcher's options (AC1)")
    own_seen = [c for c in own if c[1] != "<absent>" and not c[2]]
    assert all(v is False for _, v, _d in own_seen), f"with the dispatcher's own options (fastmath False) a twin was compiled with fastmath {own_seen}"
