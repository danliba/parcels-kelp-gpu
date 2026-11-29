"""G4.1 find_elements (tolerances.yaml P4.G4.1 find_elements; MERGE_SPEC v1.48 FK6, v1.58 CR5).

GPU `find_elements(mesh, lon, lat)` (parcels.gpu.cuda.interfaces, the GPU step mesh) against F-C search/find_elements.npz (the CPU build at
tag gate-P3, MERGE_SPEC v1.65 F-C (6)): (1) the element centroids: exact (gated), the F-S corner / centroid fixture of the same mesh; (2) the
10^5 random points of the crop (default_rng(20131001), stored with their CPU result): exact except at points within 1e-9 degrees of an
element edge (counted and reported; the count outside the band must be 0, the band count is expected 0); (3) the mesh nodes: reported only
(they lie on element edges by construction); non-finite points give -1. The input arrays are not modified; the result is (P,) int64.
"""
import numpy as np

import p2lib
import parcels.gpu.cuda.interfaces as ci
import _gpulib as G

BAND_DEG = 1.0e-9                  # FK6 / tolerances P4.G4.1 find_elements: "within 1e-9 degrees of an element edge"


def _gpu(lon, lat):
    gm = G.gpu_step_mesh()
    lon_in, lat_in = np.ascontiguousarray(lon, np.float64), np.ascontiguousarray(lat, np.float64)
    keep = (lon_in.copy(), lat_in.copy())
    out = ci.find_elements(gm, lon_in, lat_in)
    return gm, out, G.same_bits(lon_in, keep[0]) and G.same_bits(lat_in, keep[1])


def _edge_distance_deg(lon, lat, corners_lon, corners_lat):
    """Planar distance in degrees from each point to the nearest edge of the quad with the given (4,) corners (SW, SE, NE, NW order)."""
    best = np.full(len(lon), np.inf)
    for a in range(4):
        b = (a + 1) % 4
        x0, y0, x1, y1 = corners_lon[a], corners_lat[a], corners_lon[b], corners_lat[b]
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        t = np.clip(((lon - x0) * dx + (lat - y0) * dy) / (L2 if L2 > 0 else 1.0), 0.0, 1.0)
        best = np.minimum(best, np.hypot(lon - (x0 + t * dx), lat - (y0 + t * dy)))
    return best


def test_centroids_are_found_in_their_own_element_exactly(record_property):
    ref = G.cref("search/find_elements.npz")
    gm, out, untouched = _gpu(ref["centroid_lon"], ref["centroid_lat"])
    assert out.dtype == np.int64 and out.shape == ref["centroid_lon"].shape
    assert untouched, "find_elements modified its input arrays"
    diff = np.nonzero(out != ref["centroid_elem"])[0]
    record_property("n_points", int(len(out)))
    record_property("n_differ", int(len(diff)))
    assert len(out) == int(len(gm.elem_ji))
    assert not len(diff), f"{len(diff)} centroids differ from F-C, first element indices {diff[:5].tolist()}"
    assert (out == np.arange(len(out))).all(), "a centroid must lie in its own element"


def test_random_points_equal_the_cpu_result_outside_the_edge_band(record_property):
    ref = G.cref("search/find_elements.npz")
    lon, lat, cpu = ref["random_lon"], ref["random_lat"], ref["random_elem"]
    gm, out, untouched = _gpu(lon, lat)
    assert untouched
    assert out.dtype == np.int64 and out.shape == cpu.shape
    diff = np.nonzero(out != cpu)[0]
    cl, ca = np.asarray(gm.corner_lon), np.asarray(gm.corner_lat)
    in_band, outside = [], []
    for i in diff:
        dists = []
        for e in (int(out[i]), int(cpu[i])):
            if e >= 0:
                dists.append(float(_edge_distance_deg(lon[i:i + 1], lat[i:i + 1], cl[e], ca[e])[0]))
        (in_band if dists and min(dists) <= BAND_DEG else outside).append(int(i))
    record_property("n_points", int(len(out)))
    record_property("n_differ", int(len(diff)))
    record_property("n_differ_within_1e-9_deg_of_an_edge", len(in_band))
    record_property("n_differ_outside_the_band", len(outside))
    record_property("n_found_gpu", int((out >= 0).sum()))
    record_property("n_found_cpu", int((cpu >= 0).sum()))
    assert not outside, f"{len(outside)} points differ from the CPU outside the 1e-9 degree band, first ids {outside[:5]}"
    assert int((out >= 0).sum()) > 0 and int((cpu >= 0).sum()) > 0


def test_mesh_nodes_are_reported_not_gated(record_property):
    ref = G.cref("search/find_elements.npz")
    _, out, untouched = _gpu(ref["node_lon"], ref["node_lat"])
    assert untouched and out.dtype == np.int64 and out.shape == ref["node_lon"].shape
    record_property("n_nodes", int(len(out)))
    record_property("n_differ_from_cpu", int((out != ref["node_elem"]).sum()))
    record_property("n_found_gpu", int((out >= 0).sum()))
    record_property("n_found_cpu", int((ref["node_elem"] >= 0).sum()))


def test_non_finite_points_give_minus_one_and_do_not_disturb_the_others():
    ref = G.cref("search/find_elements.npz")
    lon = np.array([np.nan, ref["centroid_lon"][10], np.inf, ref["centroid_lon"][11], -np.inf, ref["centroid_lon"][12]], np.float64)
    lat = np.array([ref["centroid_lat"][10], np.nan, ref["centroid_lat"][11], ref["centroid_lat"][11], 5.0, ref["centroid_lat"][12]],
                   np.float64)
    _, out, untouched = _gpu(lon, lat)
    assert untouched
    assert out[[0, 1, 2, 4]].tolist() == [-1, -1, -1, -1]
    assert out[3] == 11 and out[5] == 12, "finite points next to non-finite ones must be found"


def test_points_outside_the_mesh_give_minus_one():
    far_lon = np.array([0.0, 100.0, -179.0, -85.0], np.float64)
    far_lat = np.array([0.0, 0.0, 80.0, 60.0], np.float64)
    _, out, _ = _gpu(far_lon, far_lat)
    assert (out == -1).all(), out.tolist()
