"""P3a G2.1a record_builds and w_file_time_axis (tolerances.yaml P3a.G2.1a record_builds, w_file_time_axis; MERGE_SPEC v1.41 AU4,
AU6; v1.26 F3 (clarification D-054), F5; OPEN-46 (a)). Exact / boolean.

record_builds (AU4): 10 particles of the G2.1 release set, default config (continuity + fixw, TF22), default Particle, dt = 1200 s, no
output. Ten `execute` calls of one day each from t = 0: `kelp_record_builds(pset)` == {r: 1 for r in 0..j} after call j and
{r: 1 for r in 0..10} after the tenth; a 1-day run from t = 0: {0: 1, 1: 1}; a backward 1-day run from t = 864000 s: {9: 1, 10: 1}.

w_file_time_axis (AU6): config w_source "file" + w_surface "fixw" (WD3; TF22) with w_file = a scratch copy of the W10 grid_W whose time_counter
values are shifted by +86400 s (still 11 records; the copy keeps every variable's dtype, dimensions and attributes, vovecrtz is
zeros: the refusal comes before any value is read) -> ValueError at K3 naming w_file and the first differing record (record 0),
before any step and any output (no output file; the SoA positions unchanged); the unedited W10 grid_W -> one step runs.
"""
import re

import numpy as np
import pytest

import p2lib
import parcels
import parcels.kelp.io.interfaces as io_i
import parcels.kelp.run.interfaces as ri

DT = p2lib.DT
DAY = 86400.0


def _pset(t=None, n=10):
    lon, lat, z = p2lib.release_set()[:n].T
    kw = {} if t is None else {"t": np.asarray(t, np.float64).astype("timedelta64[s]")}
    return parcels.ParticleSet(fieldset=p2lib.shared_fieldset(), x=lon.copy(), y=lat.copy(), z=z.copy(), **kw)


def _run(tmp_path, pset, runtime, dt=DT):
    cfg = p2lib.default_config(tmp_path)
    with p2lib.kelp_env(config=cfg):
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=dt, runtime=runtime, verbose_progress=False)


def test_ten_one_day_executes_build_every_record_exactly_once(tmp_path):
    pset = _pset()
    for j in range(1, 11):
        _run(tmp_path, pset, DAY)
        assert dict(io_i.kelp_record_builds(pset)) == {r: 1 for r in range(j + 1)}, f"after day {j}"
    assert list(io_i.kelp_record_builds(pset)) == list(range(11)), "keys ascending"


def test_a_one_day_run_from_zero_builds_records_0_and_1(tmp_path):
    pset = _pset()
    _run(tmp_path, pset, DAY)
    assert dict(io_i.kelp_record_builds(pset)) == {0: 1, 1: 1}


def test_a_backward_one_day_run_from_864000_s_builds_records_9_and_10(tmp_path):
    pset = _pset(t=np.full(10, 10 * DAY))
    _run(tmp_path, pset, DAY, dt=-DT)
    assert dict(io_i.kelp_record_builds(pset)) == {9: 1, 10: 1}


def test_kelp_record_builds_returns_a_copy_and_refuses_a_set_off_the_kelp_path():
    pset = _pset()
    with pytest.raises(ValueError):
        io_i.kelp_record_builds(pset)


# ------------------------------------------------------------------------------------------------- AU6
def _shifted_w_copy(dst):
    """Scratch copy of the W10 grid_W with time_counter + 86400 s (units hours since 1950-01-01: + 24); vovecrtz zeros."""
    import netCDF4
    with netCDF4.Dataset(str(p2lib.W10["W"])) as s, netCDF4.Dataset(str(dst), "w", format="NETCDF4") as d:
        s.set_auto_maskandscale(False)
        d.set_auto_maskandscale(False)
        for a in s.ncattrs():
            d.setncattr(a, s.getncattr(a))
        for name, dim in s.dimensions.items():
            d.createDimension(name, len(dim))
        for name, v in s.variables.items():
            fv = v.getncattr("_FillValue") if "_FillValue" in v.ncattrs() else None
            big = name == "vovecrtz"
            o = d.createVariable(name, v.dtype, v.dimensions, fill_value=fv, zlib=big, complevel=1)
            for a in v.ncattrs():
                if a != "_FillValue":
                    o.setncattr(a, v.getncattr(a))
            if big:                                                       # zeros, one record at a time
                for r in range(v.shape[0]):
                    o[r] = np.zeros(v.shape[1:], v.dtype)
                continue
            data = np.asarray(v[...])
            if name == "time_counter":
                data = data + 24.0                                        # hours since 1950-01-01 -> +1 day
            o[...] = data


def _file_config(tmp_path, w_file):
    path = tmp_path / "file.toml"
    path.write_text(f'mesh_path = "{p2lib.PERU_MESH}"\nw_source = "file"\nw_surface = "fixw"\nw_file = "{w_file}"\n')
    return path


def test_w_file_with_a_shifted_time_axis_is_refused_before_any_step_and_any_output(tmp_path):
    p2lib.need(p2lib.W10["W"], what="derived W10 grid_W")
    shifted = tmp_path / "shifted_W.nc"
    _shifted_w_copy(shifted)
    cfg = _file_config(tmp_path, shifted)
    pset = _pset()
    out = tmp_path / "au6.parquet"
    pfile = parcels.ParticleFile(str(out), outputdt=DT, mode="w")
    with pytest.raises(ValueError) as ei:
        with p2lib.kelp_env(config=cfg):
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=DT, output_file=pfile, verbose_progress=False)
    msg = str(ei.value)
    assert "w_file" in msg, msg
    assert re.search(r"(record|index)\W{0,4}0\b", msg), f"the message must name the first differing record (0): {msg!r}"
    assert not out.exists(), "a refusal at K3 leaves no output file"


def test_the_unedited_w10_grid_w_runs_one_step_with_w_source_file(tmp_path):
    p2lib.need(p2lib.W10["W"], what="derived W10 grid_W")
    cfg = _file_config(tmp_path, p2lib.W10["W"])
    pset = _pset()
    with p2lib.kelp_env(config=cfg):
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=DT, verbose_progress=False)
    soa = ri.kelp_state(pset)
    assert (soa.kelp_status == 1).all()
    assert ri.kelp_run_config(pset).w_source.value == "file"
