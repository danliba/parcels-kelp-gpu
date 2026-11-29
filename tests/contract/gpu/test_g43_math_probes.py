"""G4.3 math_probes (tolerances.yaml P4.G4.3 math_probes; MERGE_SPEC v1.48 FK10, FK7, v1.17 M2, M3). Exact: abs 0, rel 0, bit patterns (uint64).

math_mode_probes() returns {name: (cpu_bits, gpu_bits)}: every gated entry (key not starting with "report_") has equal bit patterns; exactly one entry is reported
only, "report_m2_plain" (the plain a * b + c, FK10). Beyond equality, the test checks what the entries must BE (independent expected values computed here with NumPy
and Python floats): the helper form of a * b + c for a = 1 + 2^-30, b = 1 - 2^-30, c = -1 is 0.0 (contracted it would be -2^-60); 1.0 / 3.0; sqrt(2.0); the exact
widening of the float32 denormal 1e-40; the sum start (+0.0 + -0.0 = +0.0); and FK7's edge inputs (wrap of +-180, +-540, -0.0, 179.99999999999997, 1e-300, NaN; clamp of
+-90, +-90.000000000001, NaN; maximum of (-0.0, 0.0), (0.0, -0.0), (NaN, 0.0), (-1e-300, 0.0)) appear among the CPU bit patterns with the NumPy semantics of FK7.
"""
import struct

import numpy as np

import parcels.gpu.cuda.interfaces as ci


def _bits(x) -> int:
    return struct.unpack("<Q", struct.pack("<d", float(x)))[0]


def _probes():
    p = ci.math_mode_probes()
    assert isinstance(p, dict) and p, "math_mode_probes() returned nothing"
    for k, v in p.items():
        assert isinstance(v, tuple) and len(v) == 2 and all(isinstance(b, int) and 0 <= b < 2 ** 64 for b in v), f"{k}: {v!r} is not (cpu_bits, gpu_bits)"
    return p


def _gated(p):
    return {k: v for k, v in p.items() if not k.startswith("report_")}


def test_every_gated_probe_has_equal_cpu_and_gpu_bit_patterns(record_property):
    p = _probes()
    g = _gated(p)
    record_property("n_gated", len(g))
    record_property("reported", {k: [hex(b) for b in v] for k, v in p.items() if k.startswith("report_")})
    assert len(g) >= 20, f"too few gated probes ({len(g)}): M2, M3, the sum start and FK7's edge inputs make more than 20"
    bad = {k: [hex(b) for b in v] for k, v in g.items() if v[0] != v[1]}
    assert not bad, bad


def test_only_the_plain_m2_form_is_reported_not_gated(record_property):
    p = _probes()
    rep = [k for k in p if k.startswith("report_")]
    assert rep == ["report_m2_plain"], rep
    cpu, gpu = p["report_m2_plain"]
    record_property("report_m2_plain_cpu", hex(cpu))
    record_property("report_m2_plain_gpu", hex(gpu))
    assert cpu == _bits(0.0), "on the CPU the plain a * b + c is 0.0 (no contraction, M2)"


def test_m2_the_helper_form_of_a_times_b_plus_c_is_zero_not_minus_two_pow_minus_60():
    g = _gated(_probes())
    a, b, c = 1.0 + 2.0 ** -30, 1.0 - 2.0 ** -30, -1.0
    assert (a * b) + c == 0.0 and _bits(0.0) == 0
    zero = [k for k, v in g.items() if v == (0, 0)]
    assert zero, "no gated probe returns +0.0 on both builds (the M2 helper form)"
    contracted = _bits(-2.0 ** -60)
    assert not [k for k, v in g.items() if v[1] == contracted], "a gated GPU probe holds the contracted value -2^-60 (an FMA was formed)"
    m2 = [k for k in g if "m2" in k.lower()]
    assert all(g[k] == (0, 0) for k in m2), {k: g[k] for k in m2}


def test_m3_division_sqrt_and_the_float32_denormal_widening_are_exact_and_equal():
    g = _gated(_probes())
    cpu = {v[0] for v in g.values()}
    gpu = {v[1] for v in g.values()}
    expected = {"1/3": _bits(1.0 / 3.0), "sqrt2": _bits(np.sqrt(2.0)), "widen(f32 1e-40)": _bits(np.float64(np.float32(1e-40)))}
    for name, e in expected.items():
        assert e in cpu, f"{name}: the CPU value {hex(e)} is not among the gated probes"
        assert e in gpu, f"{name}: the GPU value {hex(e)} is not among the gated probes"


def test_fk10_the_rk4_sum_start_plus_zero_plus_minus_zero_is_plus_zero():
    g = _gated(_probes())
    assert (0.0 + -0.0) == 0.0 and _bits(0.0 + -0.0) == 0
    assert any(v == (0, 0) for v in g.values()), "the sum start probe (+0.0 + -0.0 = +0.0) is missing"


def _wrap(x):
    return ((np.float64(x) + 180.0) % 360.0) - 180.0


def _clamp(x):
    x = np.float64(x)
    return np.float64(-90.0) if x < -90.0 else (np.float64(90.0) if x > 90.0 else x)


def _maximum(x, y):
    return np.maximum(np.float64(x), np.float64(y))


def test_fk7_numpy_edge_inputs_of_wrap_clamp_and_maximum_appear_with_numpy_semantics():
    g = _gated(_probes())
    cpu = {v[0] for v in g.values()}
    gpu = {v[1] for v in g.values()}
    nan = float("nan")
    cases = {}
    with np.errstate(all="ignore"):
        for x in (180.0, -180.0, 540.0, -540.0, -0.0, 179.99999999999997, 1e-300, nan):
            cases[f"wrap({x!r})"] = _bits(_wrap(x))
        for x in (90.0, -90.0, 90.000000000001, -90.000000000001, nan):
            cases[f"clamp({x!r})"] = _bits(_clamp(x))
        for x, y in ((-0.0, 0.0), (0.0, -0.0), (nan, 0.0), (-1e-300, 0.0)):
            cases[f"maximum({x!r}, {y!r})"] = _bits(_maximum(x, y))
    missing = {k: hex(b) for k, b in cases.items() if b not in cpu or b not in gpu}
    assert not missing, f"expected FK7 bit patterns missing from the probes (CPU or GPU side): {missing}"
