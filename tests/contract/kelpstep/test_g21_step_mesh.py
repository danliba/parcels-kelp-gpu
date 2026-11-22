"""G2.1 step_mesh (tolerances.yaml P2.G2.1 step_mesh; MERGE_SPEC v1.24 K4, v1.12 S9 and "R-007 edge point", v1.28 F-S).
Exact (abs 0, rel 0): integer arrays equal, float64 corners bit-identical.

(1) build_step_mesh(convert_mesh(derived mesh)): elem_ji, n_wet, corner_lon, corner_lat vs the KELP step-static fixture;
the first n_wet rows equal ConvertedMesh.elem_ji, the rows from n_wet on are the dry ring (nlev == 0 at their (j, i)).
(2) find_elements vs KELP's containing element for the 10000 starting positions of each of the 11 per-step states, the
edge-case fixture's start points (elem0) and the fixture's probe points (nodes, edge midpoints, the R-007 edge point,
points just outside the ring).
The R-007 edge point (x = glamf[:, 256] = -79.70833587646484, y = midpoint of the edge segment of row j* by the v1.12 rule) is
re-derived here from the P1 fixture and the derived mesh and must be among the probes together with its lower node.
"""
import dataclasses

import numpy as np
import pytest

import p1lib
import p2lib
import parcels.gpu.step.interfaces as si


def test_static_arrays_equal_the_kelp_fixture(record_property):
    fx = p2lib.step_static()
    sm = p2lib.step_mesh()
    assert int(sm.n_wet) == int(fx["n_wet"])
    assert sm.elem_ji.dtype == np.int64 and sm.elem_ji.shape == fx["elem_ji"].shape
    assert np.array_equal(sm.elem_ji, fx["elem_ji"]), "elem_ji differs from KELP's element order"
    for name in ("corner_lon", "corner_lat"):
        a = getattr(sm, name)
        assert a.dtype == np.float64 and a.shape == fx[name].shape == (len(fx["elem_ji"]), 4)
        assert np.array_equal(p2lib.bits(a), p2lib.bits(fx[name])), f"{name} not bit-identical to KELP (SW, SE, NE, NW)"
    record_property("n_elements", int(len(sm.elem_ji)))
    record_property("n_wet", int(sm.n_wet))
    record_property("n_ring", int(len(sm.elem_ji) - sm.n_wet))


def test_wet_part_equals_converted_mesh_and_ring_is_dry(record_property):
    """The first n_wet rows == ConvertedMesh.elem_ji; rows n_wet.. have nlev == 0 at their (j, i) (one ring of dry elements)."""
    mesh = p2lib.get_mesh()
    sm = p2lib.step_mesh()
    n = int(sm.n_wet)
    assert n == len(mesh.elem_ji)
    assert np.array_equal(sm.elem_ji[:n], mesh.elem_ji)
    ring = sm.elem_ji[n:]
    assert len(ring) > 0
    assert (mesh.nlev[ring[:, 0], ring[:, 1]] == 0).all(), "a ring element has wet levels"
    wet = sm.elem_ji[:n]
    assert (mesh.nlev[wet[:, 0], wet[:, 1]] > 0).all()
    assert len({tuple(r) for r in sm.elem_ji.tolist()}) == len(sm.elem_ji), "duplicate elements"
    assert sm.converted is mesh or (np.array_equal(sm.converted.nlev, mesh.nlev)
                                    and np.array_equal(sm.converted.zw, mesh.zw)), "StepMesh.converted is not the Phase 1 mesh"
    record_property("n_ring", int(len(ring)))


def test_build_step_mesh_is_deterministic_and_refuses_other_layouts():
    mesh = p2lib.get_mesh()
    a, b = si.build_step_mesh(mesh), si.build_step_mesh(mesh)
    assert np.array_equal(a.elem_ji, b.elem_ji) and a.n_wet == b.n_wet
    assert np.array_equal(p2lib.bits(a.corner_lon), p2lib.bits(b.corner_lon))
    assert np.array_equal(p2lib.bits(a.corner_lat), p2lib.bits(b.corner_lat))
    # D-062: KelpLayout.__post_init__ refuses these at construction, so build them bypassing it.
    for override in ({"periodic": True}, {"fold": "T"}):
        bad = object.__new__(type(mesh.layout))
        for f in dataclasses.fields(mesh.layout):
            object.__setattr__(bad, f.name, override.get(f.name, getattr(mesh.layout, f.name)))
        other = dataclasses.replace(mesh, layout=bad)
        with pytest.raises(ValueError):
            si.build_step_mesh(other)


@pytest.mark.parametrize("hour", p2lib.HOURS, ids=[f"h{h:03d}" for h in p2lib.HOURS])
def test_find_elements_at_the_start_positions(hour, record_property):
    """find_elements of the 10000 start positions of the F-P state == KELP's elem0 (-1 where in no element)."""
    s = p2lib.start_state(hour)
    sm = p2lib.step_mesh()
    lon, lat = s["lon"].copy(), s["lat"].copy()
    got = si.find_elements(sm, lon, lat)
    assert got.dtype == np.int64 and got.shape == s["elem0"].shape
    assert np.array_equal(got, s["elem0"]), f"{int((got != s['elem0']).sum())} start positions in another element than KELP"
    assert np.array_equal(lon, s["lon"]) and np.array_equal(lat, s["lat"]), "find_elements modified its input"
    record_property("n_points", int(len(got)))
    record_property("n_none", int((got == -1).sum()))


def test_find_elements_at_the_probe_points(record_property):
    """Probes (nodes, edge midpoints, interior, outside the ring, the R-007 edge point): the same element as KELP, ring
    elements (index >= n_wet) found, -1 outside."""
    fx = p2lib.step_static()
    sm = p2lib.step_mesh()
    got = si.find_elements(sm, fx["probe_lon"].copy(), fx["probe_lat"].copy())
    want = fx["probe_elem"]
    assert len(want) >= 2000
    bad = np.nonzero(got != want)[0]
    assert len(bad) == 0, f"{len(bad)} of {len(want)} probes in another element than KELP, first probes {bad[:5].tolist()}"
    n_wet = int(sm.n_wet)
    record_property("n_probes", int(len(want)))
    record_property("n_probe_ring", int((want >= n_wet).sum()))
    record_property("n_probe_none", int((want == -1).sum()))
    assert (want >= n_wet).any() and (want == -1).any(), "probe set has no ring element or no outside point"


def test_r007_edge_point_and_lower_node_are_probes():
    """The R-007 edge point by the v1.12 rule is re-derived from the P1 fixture (nlev, zw, e3b) and the derived mesh and is
    among the probes (x, y) together with its lower node (x, gphif[j* - 1, 256]); their elements are KELP's (via find_elements)."""
    fx = p2lib.step_static()
    mf = p1lib.mesh_file()
    s = p1lib.static()
    nlev, zw, e3b = s["nlev"], s["zw"], s["e3b"]
    glamf, gphif = mf["glamf"].astype(np.float64), mf["gphif"].astype(np.float64)
    assert (glamf[:, 256] == glamf[0, 256]).all()
    x = float(glamf[0, 256])
    assert x == -79.70833587646484
    H = np.where(nlev > 0, zw[np.maximum(nlev.astype(np.int64) - 1, 0)] + e3b, 0.0)
    q = (nlev >= 1) & (H > 300.0)
    ny = q.shape[0]
    cand = [(abs((gphif[j - 1, 256] + gphif[j, 256]) / 2.0 + 10.0), j) for j in range(3, ny - 1)
            if q[j - 1, 256] and q[j - 1, 257] and q[j, 256] and q[j, 257]]
    assert cand, "no row satisfies the R-007 rule"
    jstar = min(cand)[1]                           # tuple order: smallest |y + 10|, then the smaller j
    y = (gphif[jstar - 1, 256] + gphif[jstar, 256]) / 2.0
    ylow = gphif[jstar - 1, 256]
    assert fx["info"]["r007_edge_point"]["j_star"] == jstar
    sm = p2lib.step_mesh()
    for (px, py), what in (((x, y), "R-007 edge point"), ((x, ylow), "lower node")):
        idx = np.nonzero((fx["probe_lon"] == px) & (fx["probe_lat"] == py))[0]
        assert len(idx) >= 1, f"{what} ({px!r}, {py!r}) is not among the probes"
        got = si.find_elements(sm, np.array([px]), np.array([py]))
        assert int(got[0]) == int(fx["probe_elem"][idx[0]]), f"{what}: element differs from KELP's"


def test_find_elements_at_the_edge_case_start_points(record_property):
    """The F-E start points (index 0 of lon, lat): find_elements == elem0 of every case (F-E fixture must exist)."""
    ec = p2lib.edge_cases()
    sm = p2lib.step_mesh()
    got = si.find_elements(sm, ec["lon"][:, 0].copy(), ec["lat"][:, 0].copy())
    assert np.array_equal(got, ec["elem0"]), f"{int((got != ec['elem0']).sum())} edge-case start points differ from KELP's elem0"
    rows = np.array([str(r) for r in ec["row"]])
    n_wet = int(sm.n_wet)
    s7 = rows == "S7"
    assert (got[s7] >= n_wet).any() and (got[s7] == -1).any(), "S7: ring points (index >= n_wet) and inland points (-1) expected"
    assert (got[~s7] >= 0).all(), "only the S7 inland points lie in no element"
    record_property("n_cases", int(len(got)))
