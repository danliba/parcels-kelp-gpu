"""G4.1 w_field and w_at_seam_twin (tolerances.yaml P4.G4.1 w_field, w_at_seam_twin; MERGE_SPEC v1.47 DM3, v1.17 M6, v1.5 W9, W11).

The GPU W twins of parcels.gpu.cuda.interfaces (`w_from_continuity`, `surface_fix`, `w_at_seam`; one thread per column, host arrays in and
out) against the CPU functions of parcels.gpu.interfaces on the W10 fixture records {0, 10} (abs 0, rel 0: bit patterns). The inputs are
built from Phase 1 functions only (CR7): face_velocities, face_fluxes, the mesh area / nlev, interface_depth / column_depth (d, H), and,
for the FILE branch, the raw W of the same record decoded as the P1 tests do (p1lib.file_w_seam_input; float32, positive up, land NaN).
Gated: float64 (K+1, ny, nx), every point (wet, land, frame, below the floor: exactly 0.0 at k >= nlev); no non-finite value; the inputs
are not modified; the dtype refusals of v1.5 W9 are raised before any launch (ValueError naming the argument and "float64").
"""
import numpy as np
import pytest

import p1lib
import p2lib
import parcels.gpu.cuda.interfaces as ci
import parcels.gpu.interfaces as gi
import _gpulib as G

RECORDS = p1lib.RECORDS
PAIRS = [("CONTINUITY", "RESIDUAL"), ("CONTINUITY", "FIXW"), ("FILE", "RESIDUAL"), ("FILE", "FIXW")]
PAIR_IDS = [f"{a}-{b}" for a, b in PAIRS]


def _mesh_inputs(record):
    from parcels.kelp import interfaces as ki
    m = p2lib.get_mesh()
    u, v = ki.face_velocities(p2lib.W10["U"], p2lib.W10["V"], record, m)
    fu, fv = ki.face_fluxes(u, v, m)
    d, H = p2lib.seam_dh()
    return m, fu, fv, d, H


def _check(a, b, what, record_property):
    """Bitwise equality of two float64 arrays, reported; returns the number of differing points."""
    assert a.dtype == np.float64 and a.shape == b.shape, f"{what}: dtype {a.dtype} shape {a.shape} vs {b.shape}"
    assert np.isfinite(a).all(), f"{what}: non-finite values on the GPU (no NaN expected)"
    bad = G.differing(a, b)
    record_property(f"{what}.n_compared", int(a.size))
    record_property(f"{what}.n_fail", int(bad.sum()))
    return int(bad.sum()), np.argwhere(bad)[:3].tolist()


@pytest.mark.parametrize("record", RECORDS)
def test_w_from_continuity_equals_the_cpu_bit_for_bit(record, record_property):
    m, fu, fv, _, _ = _mesh_inputs(record)
    cpu = gi.w_from_continuity(fu, fv, m.area, m.nlev)
    fu0, fv0 = fu.copy(), fv.copy()
    gpu = ci.w_from_continuity(fu, fv, m.area, m.nlev)
    n_bad, first = _check(gpu, cpu, f"w_from_continuity.rec{record}", record_property)
    assert n_bad == 0, f"{n_bad} points differ, first at {first}"
    assert gpu.shape == (G.K + 1, *m.nlev.shape)
    assert (gpu[G.K] == 0.0).all(), "w[K] must be 0"
    below = np.arange(G.K + 1)[:, None, None] >= m.nlev[None]
    assert (gpu[below] == 0.0).all(), "w must be exactly 0.0 at k >= nlev"
    assert G.same_bits(fu, fu0) and G.same_bits(fv, fv0), "the inputs were modified"
    assert int((gpu != 0.0).sum()) > 0


@pytest.mark.parametrize("record", RECORDS)
def test_surface_fix_equals_the_cpu_bit_for_bit(record, record_property):
    m, fu, fv, d, H = _mesh_inputs(record)
    w = gi.w_from_continuity(fu, fv, m.area, m.nlev)
    cw, ccorr = gi.surface_fix(w.copy(), d, H, m.nlev)
    w_in = w.copy()
    gw, gcorr = ci.surface_fix(w_in, d, H, m.nlev)
    for name, a, b in (("w_fixed", gw, cw), ("correction", gcorr, ccorr)):
        n_bad, first = _check(a, b, f"surface_fix.{name}.rec{record}", record_property)
        assert n_bad == 0, f"{name}: {n_bad} points differ, first at {first}"
    assert G.same_bits(w_in, w), "surface_fix modified its input"


@pytest.mark.parametrize("record", RECORDS)
@pytest.mark.parametrize("source,surface", PAIRS, ids=PAIR_IDS)
def test_w_at_seam_twin_equals_the_cpu_for_all_four_pairs(record, source, surface, record_property):
    """w_at_seam_twin: CONTINUITY / FILE x RESIDUAL / FIXW, float64 (K+1, ny, nx), exactly 0.0 at k >= nlev."""
    p2lib.need_p1()
    m, fu, fv, d, H = _mesh_inputs(record)
    sf = G.wsurface(surface)
    if source == "CONTINUITY":
        w_cont = gi.w_from_continuity(fu, fv, m.area, m.nlev)
        cpu = gi.w_at_seam(w_cont.copy(), None, gi.WSource.CONTINUITY, sf, d, H, m.nlev)
        args = (w_cont.copy(), None)
    else:
        w_file = p1lib.file_w_seam_input(record)
        cpu = gi.w_at_seam(None, w_file.copy(), gi.WSource.FILE, sf, d, H, m.nlev)
        args = (None, w_file.copy())
    gpu = ci.w_at_seam(args[0], args[1], G.wsource(source), sf, d, H, m.nlev)
    n_bad, first = _check(gpu, cpu, f"w_at_seam.{source}.{surface}.rec{record}", record_property)
    assert n_bad == 0, f"{n_bad} points differ, first at {first}"
    below = np.arange(G.K + 1)[:, None, None] >= m.nlev[None]
    assert (gpu[below] == 0.0).all(), "exactly 0.0 at k >= nlev for every source and surface"
    assert int((gpu != 0.0).sum()) > 0
    held = (args[0] if args[0] is not None else args[1])
    ref = (w_cont if source == "CONTINUITY" else w_file)
    assert G.same_bits(held, ref), "w_at_seam modified its input"


# ------------------------------------------------------------------------------------------------- refusals (v1.5 W9), before any launch
def test_float32_flux_or_area_and_floating_nlev_are_refused_before_any_launch():
    m, fu, fv, d, H = _mesh_inputs(0)
    for name, args in (("flux_u", (fu.astype(np.float32), fv, m.area, m.nlev)),
                       ("flux_v", (fu, fv.astype(np.float32), m.area, m.nlev)),
                       ("area", (fu, fv, m.area.astype(np.float32), m.nlev))):
        with pytest.raises(ValueError, match="float64"):
            ci.w_from_continuity(*args)
    with pytest.raises(ValueError):
        ci.w_from_continuity(fu, fv, m.area, m.nlev.astype(np.float64))


def test_surface_fix_and_w_at_seam_refuse_wrong_dtypes_and_inconsistent_depths():
    m, fu, fv, d, H = _mesh_inputs(0)
    w = gi.w_from_continuity(fu, fv, m.area, m.nlev)
    with pytest.raises(ValueError, match="float64"):
        ci.surface_fix(w.astype(np.float32), d, H, m.nlev)
    with pytest.raises(ValueError):
        ci.surface_fix(w, d.astype(np.float32), H, m.nlev)
    with pytest.raises(ValueError, match="float64"):
        ci.w_at_seam(w.astype(np.float32), None, gi.WSource.CONTINUITY, gi.WSurface.RESIDUAL, d, H, m.nlev)
    # W9 allows a float32 or float64 w_file_up (OPEN-77, D-142): a float64 one is accepted and equals the CPU result
    w64 = p1lib.file_w_seam_input(0).astype(np.float64)
    cpu64 = gi.w_at_seam(None, w64.copy(), gi.WSource.FILE, gi.WSurface.RESIDUAL, d, H, m.nlev)
    gpu64 = ci.w_at_seam(None, w64.copy(), gi.WSource.FILE, gi.WSurface.RESIDUAL, d, H, m.nlev)
    assert G.same_bits(gpu64, cpu64), "a float64 w_file_up must be accepted and equal the CPU result"
    bad_H = H.copy()
    wet = m.nlev > 2
    bad_H[wet] = bad_H[wet] * 1.001                                         # d[nlev] != H at a wet column (v1.5 W11)
    with pytest.raises(ValueError):
        ci.surface_fix(w, d, bad_H, m.nlev)
