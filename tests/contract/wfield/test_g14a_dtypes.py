"""P2a G1.4a seam_w_input_dtypes (tolerances.yaml P2a.G1.4a seam_w_input_dtypes; MERGE_SPEC v1.5 W9, audit I6-2, OPEN-21 (a)
approved D-052: refuse). Boolean: every case must hold. Fixture record 0.

For each call w_from_continuity(flux_u, flux_v, area, nlev), surface_fix(w, d, H, nlev), column_depth(zw, nlev, e3b),
interface_depth(zw, nlev, e3b), w_at_seam(w_cont, None, CONTINUITY, FIXW and RESIDUAL, d, H, nlev), and for each floating
argument listed in W9: the call with that one argument cast to float32 raises ValueError whose message contains the argument
name and "float64"; the same with the argument cast to int64; nlev cast to float64 raises ValueError naming nlev.
w_at_seam(None, w_file_up as float32 and as float64, FILE, FIXW, d, H, nlev) is accepted and the two results are bit-identical.
Each parametrized case first makes the valid call (control), so a refusal can only come from the cast argument.
"""
import re

import numpy as np
import pytest

import p1lib
import p2lib
from p1lib import p1_static  # noqa: F401  (fixture)
from parcels.gpu import interfaces as gi
from parcels.kelp import interfaces as ki


def _base():
    p2lib.need_p1()
    s, r = p1lib.static(), p1lib.rec(0)
    zw, nlev, e3b = s["zw"], s["nlev"], s["e3b"]
    return {"flux_u": r["flux_u"], "flux_v": r["flux_v"], "area": s["area"], "nlev": nlev, "w": r["w_cont"], "w_cont": r["w_cont"],
            "zw": zw, "e3b": e3b, "d": gi.interface_depth(zw, nlev, e3b), "H": gi.column_depth(zw, nlev, e3b)}


# (label, callable(args dict), the floating arguments of W9 for this call)
CALLS = {
    "w_from_continuity": (lambda a: gi.w_from_continuity(a["flux_u"], a["flux_v"], a["area"], a["nlev"]),
                          ("flux_u", "flux_v", "area")),
    "surface_fix": (lambda a: gi.surface_fix(a["w"], a["d"], a["H"], a["nlev"]), ("w", "d", "H")),
    "column_depth": (lambda a: gi.column_depth(a["zw"], a["nlev"], a["e3b"]), ("zw", "e3b")),
    "interface_depth": (lambda a: gi.interface_depth(a["zw"], a["nlev"], a["e3b"]), ("zw", "e3b")),
    "w_at_seam_fixw": (lambda a: gi.w_at_seam(a["w_cont"], None, gi.WSource.CONTINUITY, gi.WSurface.FIXW, a["d"], a["H"],
                                              a["nlev"]), ("w_cont", "d", "H")),
    "w_at_seam_residual": (lambda a: gi.w_at_seam(a["w_cont"], None, gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL, a["d"],
                                                  a["H"], a["nlev"]), ("w_cont", "d", "H")),
}
CASES = [(name, arg, dt) for name, (_, args) in CALLS.items() for arg in args for dt in (np.float32, np.int64)]
CASE_IDS = [f"{n}-{a}-{np.dtype(d).name}" for n, a, d in CASES]


def _named(msg, name):
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", msg) is not None


@pytest.mark.parametrize("name,arg,dtype", CASES, ids=CASE_IDS)
def test_cast_float_argument_is_refused(name, arg, dtype, p1_static):
    call, _ = CALLS[name]
    args = _base()
    call(args)                                                            # control: the valid call is accepted
    bad = dict(args)
    bad[arg] = np.asarray(args[arg]).astype(dtype)
    with pytest.raises(ValueError) as ei:
        call(bad)
    msg = str(ei.value)
    assert _named(msg, arg), f"message must name the argument {arg!r}: {msg!r}"
    assert "float64" in msg, f"message must contain 'float64': {msg!r}"


NLEV_CALLS = list(CALLS)


@pytest.mark.parametrize("name", NLEV_CALLS)
def test_nlev_policy_integer_of_any_width_accepted_floating_refused(name, p1_static):
    """nlev of any integer width (int32, int64) is accepted and gives the same result; nlev cast to float64 raises ValueError
    naming nlev."""
    call, _ = CALLS[name]
    args = _base()
    ref = call(args)
    ref = ref if isinstance(ref, tuple) else (ref,)
    for dtype in (np.int32, np.int64):
        ok = dict(args)
        ok["nlev"] = args["nlev"].astype(dtype)
        out = call(ok)
        out = out if isinstance(out, tuple) else (out,)
        for x, y in zip(ref, out):
            assert np.array_equal(x, y), f"{name}: nlev {np.dtype(dtype).name} changes the result"
    bad = dict(args)
    bad["nlev"] = args["nlev"].astype(np.float64)
    with pytest.raises(ValueError) as ei:
        call(bad)
    assert _named(str(ei.value), "nlev"), f"message must name nlev: {ei.value}"


def test_file_w_float32_and_float64_are_accepted_and_bit_identical(p1_static):
    args = _base()
    raw, fv = p1lib.raw_record("W", "vovecrtz", 0)
    w32 = ki.decode_land(raw, "W", fv)
    assert w32.dtype == np.float32
    w64 = w32.astype(np.float64)
    a = gi.w_at_seam(None, w32.copy(), gi.WSource.FILE, gi.WSurface.FIXW, args["d"], args["H"], args["nlev"])
    b = gi.w_at_seam(None, w64.copy(), gi.WSource.FILE, gi.WSurface.FIXW, args["d"], args["H"], args["nlev"])
    assert a.dtype == np.float64 and b.dtype == np.float64
    assert np.array_equal(p2lib.bits(a), p2lib.bits(b)), "float32 and float64 w_file_up give different seam W"
