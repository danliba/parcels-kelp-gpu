"""G6.1 temperature_config (tolerances.yaml P6.G6.1 temperature_config: exact; MERGE_SPEC v1.84 BC1 temperature keys, v1.85 TS1).
DRAFT (P6-T2b), not frozen.

`temperature_file` / `temperature_variable` at K3 (the first KELP-path execute of a biology set): missing file, a time axis
shifted by one record, another grid (ny, nx), an empty variable name, a variable absent from the file, a variable with the
wrong dimensions: each ValueError naming the key, before any step and before any output file; a valid pair resolves, and the
variable name is read from the setting (a scratch copy of the W10 grid_T with `votemper` renamed runs with the new name
and gives bitwise the same biology columns as the original).

TEST INPUTS (recorded): the W10 grid_T crop (11 daily records) is the valid file; the "shifted" scratch file holds
zeros (compressed) with every time_counter value + 24 h (one record); the "other grid" file is the G0.1 piece crop's grid_T
(3 records, another (ny, nx)); renamed variable "temp_scratch"; absent variable "votemper_x"; wrong dims: `nav_lon`
(y, x); 3 particles, 1 step of 1200 s, continuity + fixw, default biology table of _biolib.

The time-axis check is expected BEFORE values are read (TS1: "ValueError at K3"), so zeros in the scratch files are never
used as temperatures.
"""
from __future__ import annotations

import shutil

import numpy as np
import pytest

import p0lib
import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as B

SHIFT_H = 24.0                                         # one record, hours (the file's time unit)


def _need():
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")


def _refused_at_k3(tmp_path, table, key, name):
    cfg = B.write_run_config(tmp_path / f"{name}.toml", biology=table)
    pset = B.bio_pset(3)
    out = tmp_path / f"{name}.parquet"
    with pytest.raises(ValueError) as ei:
        B.run_kelp(pset, cfg, steps=1, out=out)
    msg = str(ei.value)
    assert key in msg, f"{name}: the message must name {key!r}: {msg}"
    assert not out.exists(), f"{name}: a refusal at K3 leaves no output file"
    return msg


def _light_copy(src, dst, shift_h=0.0):
    """A scratch grid_T with the structure of `src` (dimensions, time axis + shift_h, attributes) and zero values of votemper
    and vosaline (zlib-compressed). Never writes under ~/data."""
    import netCDF4
    with netCDF4.Dataset(str(src)) as s, netCDF4.Dataset(str(dst), "w", format="NETCDF4") as d:
        s.set_auto_maskandscale(False)
        for name, dim in s.dimensions.items():
            d.createDimension(name, len(dim))
        for name, v in s.variables.items():
            fv = v.getncattr("_FillValue") if "_FillValue" in v.ncattrs() else None
            heavy = v.ndim == 4
            o = d.createVariable(name, v.dtype, v.dimensions, fill_value=fv, zlib=heavy, complevel=1)
            for a in v.ncattrs():
                if a != "_FillValue":
                    o.setncattr(a, v.getncattr(a))
            if heavy:
                for r in range(v.shape[0]):
                    o[r] = np.zeros(v.shape[1:], v.dtype)
            elif name == "time_counter":
                o[:] = np.asarray(v[:]) + shift_h
            else:
                o[...] = v[...]


def test_ts1_valid_pair_resolves_and_runs_and_the_variable_name_is_the_setting(tmp_path):
    """TS1 / BC1 (temperature_config): the W10 grid_T with `votemper` resolves (a run of 1 step, biology on); a scratch copy
    with the variable renamed `temp_scratch` runs when (and only when) temperature_variable names it, and its biology columns
    after the step equal the original's bitwise; the old name on the renamed file is refused naming temperature_variable."""
    import netCDF4
    _need()
    ref_cfg = B.write_run_config(tmp_path / "ref.toml", biology=B.bio_table())
    ref = B.bio_pset(3)
    B.run_kelp(ref, ref_cfg, steps=1)
    st = bi.kelp_biology_state(ref)
    assert st is not None and (st.bio_age_steps[:3] == 1).all()
    renamed = tmp_path / "grid_T_renamed.nc"
    shutil.copyfile(p2lib.W10["T"], renamed)
    with netCDF4.Dataset(str(renamed), "a") as d:
        d.renameVariable("votemper", "temp_scratch")
    cfg = B.write_run_config(tmp_path / "ren.toml", biology=B.bio_table(temperature_file=str(renamed),
                                                                         temperature_variable="temp_scratch"))
    got = B.bio_pset(3)
    B.run_kelp(got, cfg, steps=1)
    st2 = bi.kelp_biology_state(got)
    for name in ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps", "bio_out_steps"):
        assert np.array_equal(getattr(st, name)[:3], getattr(st2, name)[:3]), name
    assert np.array_equal(st.bio_length[:3].view(np.uint64), st2.bio_length[:3].view(np.uint64))
    assert np.array_equal(B.bits32(st.bio_temperature[:3]), B.bits32(st2.bio_temperature[:3]))
    _refused_at_k3(tmp_path, B.bio_table(temperature_file=str(renamed), temperature_variable="votemper"),
                   "temperature_variable", "old_name")
    renamed.unlink()


def test_ts1_missing_file_is_refused_naming_temperature_file(tmp_path):
    """TS1: a temperature_file that does not exist -> ValueError naming `temperature_file` (and the path) at K3."""
    _need()
    path = str(tmp_path / "no_such_T.nc")
    msg = _refused_at_k3(tmp_path, B.bio_table(temperature_file=path), "temperature_file", "missing")
    assert path in msg


def test_ts1_time_axis_shifted_by_one_record_is_refused_naming_temperature_file(tmp_path):
    """TS1 (F3's rule: decoded record times equal element by element): the grid_T whose time axis is shifted by one record
    (+24 h) -> ValueError naming `temperature_file`; the unshifted structure copy passes this check (it fails only later, on its
    zero values being land-free water values: the shifted case must be refused for the TIME AXIS, so the message names
    `temperature_file` and not a value)."""
    _need()
    shifted = tmp_path / "shifted_T.nc"
    _light_copy(p2lib.W10["T"], shifted, shift_h=SHIFT_H)
    msg = _refused_at_k3(tmp_path, B.bio_table(temperature_file=str(shifted)), "temperature_file", "shifted")
    assert "time" in msg.lower(), f"the message must say it is the time axis: {msg}"
    same = tmp_path / "same_T.nc"
    _light_copy(p2lib.W10["T"], same, shift_h=0.0)
    cfg = B.write_run_config(tmp_path / "same.toml", biology=B.bio_table(temperature_file=str(same)))
    pset = B.bio_pset(3)
    try:
        B.run_kelp(pset, cfg, steps=1)
    except ValueError as e:                          # the zeros are water-valued: nothing to refuse; any refusal is not the time axis
        assert "time" not in str(e).lower(), f"the equal time axis was refused: {e}"


def test_ts1_other_grid_is_refused_naming_temperature_file(tmp_path):
    """TS1: a grid_T of another crop (another (ny, nx) and time axis, the G0.1 piece crop) -> ValueError naming
    `temperature_file`."""
    _need()
    piece = p0lib.forcing_paths("piece")["T"]
    p2lib.need(piece, what="piece grid_T")
    _refused_at_k3(tmp_path, B.bio_table(temperature_file=str(piece)), "temperature_file", "piece")


def test_ts1_variable_empty_absent_or_with_wrong_dimensions_is_refused_naming_temperature_variable(tmp_path):
    """TS1 / BC1: temperature_variable "" (already at resolve, naming the key and BC1), a name that is not a variable of the
    file, and a variable without dims (time, depth, y, x) (`nav_lon`: (y, x)) -> ValueError naming
    `temperature_variable` at K3, before any step and output."""
    _need()
    with pytest.raises(ValueError) as ei:
        bi.resolve_biology_table(B.bio_table(temperature_variable=""))
    assert "temperature_variable" in str(ei.value) and "MERGE_SPEC v1.84 BC1" in str(ei.value)
    _refused_at_k3(tmp_path, B.bio_table(temperature_variable="votemper_x"), "temperature_variable", "absent")
    _refused_at_k3(tmp_path, B.bio_table(temperature_variable="nav_lon"), "temperature_variable", "dims")
