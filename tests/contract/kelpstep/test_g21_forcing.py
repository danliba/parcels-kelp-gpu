"""G2.1 record_forcing (tolerances.yaml P2.G2.1 record_forcing; MERGE_SPEC v1.26 F1-F4, v1.5 W8, W11). Exact (abs 0, rel 0).

build_record_velocity(ds, r, convert_mesh(derived mesh), config with w_source continuity, w_surface residual) for r in
{0, 10}: u, v vs the P1 KELP-reader fixture u, v and w vs its w_cont, at every point; ds built twice: (a) nemo_to_sgrid of the raw
W10 crop opened with decoding off and NaN kept, (b) as oracle/golden_parcels.py builds it (fillna(0.0), the G2.3 path).
Also: w with (continuity, fixw) equals surface_fix(w_cont, d, H, nlev)[0] bitwise (v1.5 W11 through the run path).
"""
import numpy as np
import pytest

import p1lib
import p2lib
import parcels
import parcels.gpu.step.interfaces as si
import parcels.kelp.run.interfaces as ri
from parcels.gpu import interfaces as gi

RECORDS = (0, 10)


def _config(w_surface="residual"):
    return ri.resolve_run_config({"mesh_path": str(p2lib.PERU_MESH), "w_source": "continuity", "w_surface": w_surface})


@pytest.fixture(scope="module")
def datasets():
    """The two nemo_to_sgrid datasets (a) raw, decoding off, NaN kept, (b) fillna(0.0) as the stock script (file reads only)."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    import xarray as xr
    coords = xr.open_dataset(p2lib.PERU_MESH)[["glamf", "gphif"]]

    def build(decode, fill):
        def load(kind, var):
            da = xr.open_dataset(p2lib.W10[kind], decode_cf=decode, mask_and_scale=decode)[var]
            return da.fillna(0.0) if fill else da
        return parcels.convert.nemo_to_sgrid(
            fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)

    return {"raw": build(False, False), "fillna": build(True, True)}


@pytest.mark.parametrize("variant", ["raw", "fillna"])
@pytest.mark.parametrize("record", RECORDS)
def test_u_v_w_equal_the_kelp_reader_fixture_bitwise(variant, record, datasets, record_property):
    mesh = p2lib.get_mesh()
    rv = ri.build_record_velocity(datasets[variant], record, mesh, _config("residual"))
    r = p1lib.rec(record)
    assert rv.record == record
    for name, want in (("u", r["u"]), ("v", r["v"]), ("w", r["w_cont"])):
        a = getattr(rv, name)
        assert a.dtype == np.float64, f"{name} is {a.dtype}: never float32 on the parity path (v1.26 F4)"
        assert a.shape == want.shape
        p1lib.check_no_nonfinite(a, f"{name} ({variant}, record {record})")
        p1lib.exact(a, want, f"{variant}.{name}.rec{record}", record_property)


@pytest.mark.parametrize("record", RECORDS)
def test_w_with_fixw_equals_surface_fix_of_w_cont(record, datasets, record_property):
    """(continuity, fixw): w == surface_fix(w_cont, d, H, nlev)[0] bit for bit at every point (W11 through the run path)."""
    mesh = p2lib.get_mesh()
    rv = ri.build_record_velocity(datasets["fillna"], record, mesh, _config("fixw"))
    d, H = p2lib.seam_dh()
    want = gi.surface_fix(p1lib.rec(record)["w_cont"].copy(), d, H, mesh.nlev)[0]
    p1lib.check_no_nonfinite(rv.w, f"fixw w record {record}")
    p1lib.exact(rv.w, want, f"fixw.w.rec{record}", record_property)
    r = p1lib.rec(record)
    p1lib.exact(rv.u, r["u"], f"fixw.u.rec{record}", record_property)     # u, v do not depend on the W pair
    p1lib.exact(rv.v, r["v"], f"fixw.v.rec{record}", record_property)


def test_record_velocity_is_the_step_interface_type(datasets):
    rv = ri.build_record_velocity(datasets["raw"], 0, p2lib.get_mesh(), _config("residual"))
    assert isinstance(rv, si.RecordVelocity)
    assert rv.u.shape == (p1lib.K, *p2lib.get_mesh().nlev.shape) and rv.w.shape[0] == p1lib.K + 1
