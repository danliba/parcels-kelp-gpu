"""Unit test of bench/release_case2.py `draw_case2_starts` (MERGE_SPEC v1.68 BC2-BC5; P5-I1). Run from the checkout root:

    orchestra/bin/run python -m pytest bench/test_release_case2.py -q

Reads the derived Peru mesh (read-only) and converts it with the fork (a few seconds); no GPU, no forcing data.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import release                      # noqa: E402  (bench/release.py: draw_points, the D-021 rule)
import release_case2 as rc          # noqa: E402

pytestmark = pytest.mark.skipif(not Path(rc.MESH).exists(), reason=f"derived Peru mesh missing: {rc.MESH}")
N = 20000


@pytest.fixture(scope="module")
def mesh():
    cm = rc._converted(rc.MESH)
    f = rc._mesh_fields(rc.MESH)
    return {"nlev": np.asarray(cm.nlev), "zw": np.asarray(cm.zw), "e3t": np.asarray(cm.e3t), "e3b": np.asarray(cm.e3b),
            "glamu": f["glamu"], "gphiv": f["gphiv"], "e3t_0": f["e3t_0"], "tmask": f["tmask"]}


@pytest.fixture(scope="module")
def starts():
    return {lay: rc.draw_case2_starts(lay, N) for lay in rc.LAYOUTS}


def _in_cell(s, m):
    j, i = s["j"], s["i"]
    lo0, lo1 = m["glamu"][j, i - 1], m["glamu"][j, i]
    la0, la1 = m["gphiv"][j - 1, i], m["gphiv"][j, i]
    return (s["lon"] >= np.minimum(lo0, lo1)) & (s["lon"] <= np.maximum(lo0, lo1)) & \
           (s["lat"] >= np.minimum(la0, la1)) & (s["lat"] <= np.maximum(la0, la1))


@pytest.mark.parametrize("layout", rc.LAYOUTS)
def test_shapes_dtypes_and_distinct_triples(starts, layout):
    s = starts[layout]
    for key in ("lon", "lat", "z", "release_t"):
        assert s[key].dtype == np.float64 and s[key].shape == (N,)
    for key in ("j", "i", "k", "release_day"):
        assert s[key].dtype == np.int64 and s[key].shape == (N,)
    assert len(np.unique(rc._triple_keys(s["lon"], s["lat"], s["z"]))) == N          # BC5
    assert s["n_eligible"] > 0 and s["layout"] == layout and s["seed"] == rc.SEED


def test_layout_a_eligible_count_equals_draw_points_and_every_draw_satisfies_bc2(starts, mesh):
    s = starts["a"]
    _, _, n_eligible = release.draw_points()
    assert s["n_eligible"] == n_eligible
    ej, ei = rc._eligible_a(rc.MESH)
    elig = set(zip(ej.tolist(), ei.tolist()))
    assert all((int(j), int(i)) in elig for j, i in zip(s["j"], s["i"]))
    assert (s["z"] >= 5.0).all() and (s["z"] < 300.0).all()
    assert _in_cell(s, mesh).all()
    D = (mesh["e3t_0"] * mesh["tmask"]).sum(axis=0)
    assert (D[s["j"], s["i"]] > 350.0).all()
    assert (s["k"] == np.minimum(mesh["nlev"][s["j"], s["i"]] - 1,
                                 np.maximum(0, np.searchsorted(mesh["zw"], s["z"], side="right") - 1))).all()


def test_layout_b_every_draw_is_a_wet_cell_with_z_inside_its_level_cv2(starts, mesh):
    s = starts["b"]
    j, i, k, z = s["j"], s["i"], s["k"], s["z"]
    assert (j >= 1).all() and (i >= 1).all()
    assert (k >= 0).all() and (k < mesh["nlev"][j, i]).all()
    lo = mesh["zw"][k]
    assert (z >= lo).all() and (z < lo + mesh["e3t"][k, j, i]).all()
    assert _in_cell(s, mesh).all()
    wet_cells = int(((np.arange(mesh["e3t"].shape[0])[:, None, None] < mesh["nlev"][None])[:, 1:, 1:]).sum())
    assert s["n_eligible"] == wet_cells
    # the histogram of k follows the per-level wet-cell counts (5 standard errors; N is small, so only levels with >= 25 expected draws)
    per_level = (np.arange(mesh["e3t"].shape[0])[:, None, None] < mesh["nlev"][None])[:, 1:, 1:].sum(axis=(1, 2))
    p = per_level / per_level.sum()
    got = np.bincount(k, minlength=len(p))
    exp = N * p
    big = exp >= 25
    assert (np.abs(got[big] - exp[big]) <= 5 * np.sqrt(exp[big] * (1 - p[big]))).all()


def test_layout_c_every_draw_lies_in_a_band_column_recomputed_independently(starts, mesh):
    s = starts["c"]
    nlev = mesh["nlev"]
    ny, nx = nlev.shape
    j, i, z = s["j"], s["i"], s["z"]
    assert (nlev[j, i] >= 1).all() and (j >= 1).all() and (i >= 1).all()
    # an independent band test per drawn column (Chebyshev window), not the sampler's dilation
    for jj, ii in set(zip(j.tolist(), i.tolist())):
        win = nlev[max(jj - 3, 1):jj + 4, max(ii - 3, 1):ii + 4]
        near_land = bool((win == 0).any())
        near_edge = jj <= 3 or jj >= ny - 3 or ii <= 3
        assert near_land or near_edge, (jj, ii)
    H = mesh["zw"][nlev[j, i] - 1] + mesh["e3b"][j, i]
    assert (z >= 0.0).all() and (z < H).all()
    assert _in_cell(s, mesh).all()
    # the band is a set of columns: count it by the same independent rule on the whole raster
    n_band = 0
    for jj in range(1, ny):
        for ii in range(1, nx):
            if nlev[jj, ii] < 1:
                continue
            win = nlev[max(jj - 3, 1):jj + 4, max(ii - 3, 1):ii + 4]
            if (win == 0).any() or jj <= 3 or jj >= ny - 3 or ii <= 3:
                n_band += 1
    assert s["n_eligible"] == n_band


@pytest.mark.parametrize("layout", rc.LAYOUTS)
def test_deterministic_for_layout_n_seed_and_mesh(layout, starts, tmp_path):
    a = starts[layout]
    b = rc.draw_case2_starts(layout, N)
    assert all(np.array_equal(a[k], b[k]) for k in ("lon", "lat", "z", "j", "i", "k", "release_day"))
    assert rc.write_release_file(a, tmp_path / "a.npz") == rc.write_release_file(b, tmp_path / "b.npz")
    c = rc.draw_case2_starts(layout, N, seed=rc.SEED + 1)
    assert not np.array_equal(a["lon"], c["lon"])


def test_release_days_follow_bc5():
    d = rc._release_day(1_000_000)
    counts = np.bincount(d, minlength=30)
    assert counts[:10].tolist() == [33334] * 10 and counts[10:].tolist() == [33333] * 20
    assert (np.diff(d) >= 0).all() and d[0] == 0 and d[-1] == 29
    d2 = rc._release_day(2_000_000)
    c2 = np.bincount(d2, minlength=30)
    assert c2[:20].tolist() == [66667] * 20 and c2[20:].tolist() == [66666] * 10


def test_release_file_holds_lon_lat_z_release_t_in_id_order(starts, tmp_path):
    s = starts["a"]
    p = tmp_path / "r.npz"
    rc.write_release_file(s, p)
    with np.load(p) as z:
        assert sorted(z.files) == ["lat", "lon", "release_t", "z"]
        assert np.array_equal(z["lon"], s["lon"]) and np.array_equal(z["release_t"], s["release_day"] * 86400.0)


def test_unknown_layout_is_refused():
    with pytest.raises(ValueError):
        rc.draw_case2_starts("d", 10)
