"""G1.4 continuity_w (tolerances.yaml P1.G1.4 continuity_w; MERGE_SPEC v1.5 W2, v1.9). Exact (abs = rel = 0), records {0, 10}.

a = w_from_continuity(fixture flux_u, flux_v, area, nlev), (K+1, ny, nx) float64 m/s positive down, bit for bit vs fixture
w_cont; float32(a) vs fixture w_vd; no NaN / inf. Also the fixture loader of the W interfaces (schema, ValueError).
"""
import numpy as np
import pytest

import p1lib
from p1lib import p1_static  # noqa: F401  (fixture)

gi = pytest.importorskip("parcels.gpu.interfaces")


@pytest.mark.parametrize("rec", p1lib.RECORDS)
def test_w_from_continuity_bitwise(rec, p1_static, record_property):
    r = p1lib.rec(rec)
    a = gi.w_from_continuity(r["flux_u"], r["flux_v"], p1_static["area"], p1_static["nlev"])
    assert a.dtype == np.float64 and a.shape == r["w_cont"].shape == (p1lib.K + 1, *p1_static["shape"])
    p1lib.check_no_nonfinite(a, "fork continuity W")
    p1lib.exact(a, r["w_cont"], f"w_cont.rec{rec}", record_property)
    # float32(a) is the VelocityField w of the fixture (KELP velocity_float32 reader)
    p1lib.exact(a.astype(np.float32), r["w_vd"], f"w_vd_from_float32_cast.rec{rec}", record_property)
    record_property(f"w_cont.rec{rec}.max_abs_w0_wet", float(np.abs(a[0][p1_static["nlev"] > 0]).max()))


@pytest.mark.parametrize("rec", p1lib.RECORDS)
def test_continuity_w_closure_structure(rec, p1_static):
    """W2: w[nlev] = 0 and w[k] = 0 for k >= nlev at every column (land columns all 0), w[K] = 0; every wet cell is exactly
    non-divergent up to the float64 round-off of the reverse sum (checked loosely: structure, not exactness)."""
    r = p1lib.rec(rec)
    nlev = p1_static["nlev"]
    a = gi.w_from_continuity(r["flux_u"], r["flux_v"], p1_static["area"], nlev)
    below = np.arange(p1lib.K + 1)[:, None, None] >= nlev[None]
    assert (a[below] == 0.0).all(), "w must be 0.0 at k >= nlev (floor and land columns)"
    assert (a[p1lib.K] == 0.0).all()
    assert np.abs(a[0][nlev > 0]).max() > 0.0


def test_fixture_loader_schema_and_values(p1_static, record_property):
    """load_kelp_reader_fixture returns the fixture arrays unchanged (types, shapes, values) for both records."""
    for rec in p1lib.RECORDS:
        f = gi.load_kelp_reader_fixture(p1lib.KELP_DIR, rec)
        r = p1lib.rec(rec)
        assert f.record == rec
        for name in ("u", "v", "flux_u", "flux_v", "w_cont"):
            a = getattr(f, name)
            assert a.dtype == np.float64
            p1lib.exact(a, r[name], f"loader.{name}.rec{rec}", record_property)
        assert f.w_vd.dtype == np.float32
        p1lib.exact(f.w_vd, r["w_vd"], f"loader.w_vd.rec{rec}", record_property)
        for name in ("e2u", "e1v", "e3u", "e3v", "e3t", "area", "volume", "zw", "e3b"):
            p1lib.exact(getattr(f, name), p1_static[name], f"loader.{name}", record_property)
        assert f.nlev.dtype == np.int32 and np.array_equal(f.nlev, p1_static["nlev"])


@pytest.mark.parametrize("defect", ["missing_key", "wrong_dtype", "wrong_shape"])
def test_fixture_loader_refuses_schema_mismatch(defect, tmp_path):
    """Raises ValueError on any key / shape / dtype mismatch (scratch copy of the root; the golden is never written)."""
    p1lib.need_fixtures()
    (tmp_path / "static.npz").symlink_to(p1lib.KELP_DIR / "static.npz")
    r = dict(p1lib.rec(0))
    if defect == "missing_key":
        del r["w_cont"]
    elif defect == "wrong_dtype":
        r["w_vd"] = r["w_vd"].astype(np.float64)
    else:
        r["flux_u"] = r["flux_u"][:, :-1, :]
    np.savez(tmp_path / "rec000.npz", **r)
    with pytest.raises(ValueError):
        gi.load_kelp_reader_fixture(tmp_path, 0)
