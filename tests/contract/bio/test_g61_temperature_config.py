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

Added by P6-T2k (D-296 M3; MERGE_SPEC v2.00, v1.77 AC12 (v) and its test idea, v1.83 BS12): the temperature file's identity at
resume. CPU runs of 1 step on a fieldset that keeps each file's `encoding["source"]`; `temperature_file` is a symbolic link in
tmp that is re-pointed between scratch copies of the W10 grid_T (resume reads the saved path). Nothing under ~/data is written.

The time-axis check is expected BEFORE values are read (TS1: "ValueError at K3"), so zeros in the scratch files are never
used as temperatures.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

import numpy as np
import pytest

import p0lib
import p2lib
import parcels
import parcels.gpu.bio.interfaces as bi
import parcels.kelp.io.interfaces as kio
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


# ------------------------------------------------------------- the temperature file at resume (D-296 M3; AC12 (v), BS12)
FORCING_VARS = {"U": "vozocrtx", "V": "vomecrty", "W": "vovecrtz", "T": "votemper"}


def _fieldset(files: dict):
    """p2lib.make_fieldset's construction over `files` {kind: path}, keeping each field's encoding["source"] (AC12 (i); fillna
    drops it), so the checkpoint lists the files."""
    import xarray as xr

    def load(kind):
        da = xr.open_dataset(files[kind], decode_cf=True, mask_and_scale=True)[FORCING_VARS[kind]]
        filled = da.fillna(0.0)
        filled.encoding["source"] = da.encoding["source"]
        return filled

    coords = xr.open_dataset(p2lib.PERU_MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={k: load(k) for k in FORCING_VARS if k in files}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def _entry(path) -> dict:
    real = os.path.realpath(path)
    h = hashlib.sha256()
    with open(real, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return {"path": real, "size": os.path.getsize(real), "sha256": h.hexdigest()}


def _copy_t(dst: Path) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p2lib.W10["T"], dst)
    return dst


def _point(link: Path, target: Path) -> None:
    if link.is_symlink():
        link.unlink()
    link.symlink_to(target)


def _checkpointed(d: Path, name: str, fieldset, biology) -> tuple[Path, list]:
    """One step of 3 particles (biology: the [biology] table or None), then a checkpoint: (its path, meta["forcing"])."""
    cfg = B.write_run_config(d / f"{name}.toml", biology=biology)
    pset = B.bio_pset(3, fieldset=fieldset)
    B.run_kelp(pset, cfg, steps=1)
    ck = Path(kio.write_checkpoint(pset, d / f"{name}.npz"))
    with np.load(ck, allow_pickle=False) as z:
        return ck, json.loads(str(z["meta"])).get("forcing", [])


def _resume(fieldset, ck: Path):
    with p2lib.kelp_env():
        return kio.resume_from_checkpoint(fieldset, parcels.Particle, ck)


@pytest.fixture(scope="module")
def linked(tmp_path_factory):
    """A biology run whose temperature_file is a link to a scratch copy of the W10 grid_T (fieldset U, V, W: no T), checkpointed,
    and the same run without [biology]."""
    _need()
    d = tmp_path_factory.mktemp("g61_identity")
    first = _copy_t(d / "a" / "grid_T_a.nc")
    link = d / "temperature_link.nc"
    _point(link, first)
    fs = _fieldset({k: p2lib.W10[k] for k in ("U", "V", "W")})
    ck, forcing = _checkpointed(d, "bio", fs, B.bio_table(temperature_file=str(link)))
    _, forcing_off = _checkpointed(d, "off", fs, None)
    return {"dir": d, "first": first, "link": link, "fieldset": fs, "ck": ck, "forcing": forcing, "forcing_off": forcing_off}


def _assert_listed(linked):
    want = _entry(linked["first"])
    assert linked["forcing"] and linked["forcing"][-1] == want, \
        f"the last forcing entry must be the temperature file {want} (AC12 (v)); forcing = {linked['forcing']}"


def test_ac12v_temperature_file_is_the_last_forcing_entry_and_only_with_biology(linked):
    """AC12 (v): the last entry of the meta's `forcing` has the realpath, size and sha256 of the file behind the link; the same
    run without [biology] holds exactly the other entries (BS14)."""
    _assert_listed(linked)
    assert linked["forcing_off"], "precondition: the fieldset's files are listed without biology"
    assert linked["forcing"][:-1] == linked["forcing_off"], (linked["forcing"], linked["forcing_off"])


def test_ac12v_resume_with_one_temperature_value_changed_is_refused_naming_the_file_and_sha256(linked):
    """AC12 (v) / BS12: the link pointed at a second copy with one stored temperature value changed (equal shape and time axis)
    -> the resume raises ValueError naming that file and "sha256"."""
    import netCDF4
    _assert_listed(linked)
    changed = _copy_t(linked["dir"] / "b" / "grid_T_b_changed.nc")
    with netCDF4.Dataset(str(changed), "a") as d:
        v = d["votemper"]
        v.set_auto_maskandscale(False)
        fill = v.getncattr("_FillValue") if "_FillValue" in v.ncattrs() else 0
        layer = np.asarray(v[0, 0])
        j, i = np.argwhere((layer != fill) & (layer != 0))[0]
        old = layer[j, i]
        v[0, 0, j, i] = old + 1
        assert v[0, 0, j, i] != old, "the scratch copy was not changed"
    assert _entry(changed)["sha256"] != _entry(linked["first"])["sha256"]
    _point(linked["link"], changed)
    with pytest.raises(ValueError) as ei:
        _resume(linked["fieldset"], linked["ck"])
    msg = str(ei.value)
    assert changed.name in msg or linked["link"].name in msg, f"the file is not named: {msg}"
    assert "sha256" in msg.lower(), f"the item (sha256) is not named: {msg}"


def test_ac12v_resume_with_an_unchanged_copy_under_another_path_resumes(linked):
    """AC12 (v): the link pointed at an unchanged copy under another path -> it resumes (the realpath is not compared)."""
    _assert_listed(linked)
    other = _copy_t(linked["dir"] / "c" / "grid_T_c.nc")
    _point(linked["link"], other)
    assert os.path.realpath(linked["link"]) != os.path.realpath(linked["first"])
    pset = _resume(linked["fieldset"], linked["ck"])
    assert kio.kelp_run_clock(pset).step_next == 1


def test_ac12v_temperature_file_equal_to_the_fieldsets_t_source_is_one_entry_at_ts_place(tmp_path):
    """AC12 (v) with (ii): temperature_file is the source of the fieldset's T -> one entry for it, at T's place (U, V, T, then
    W), and the list equals that of the same run without [biology]."""
    _need()
    t_file = _copy_t(tmp_path / "grid_T_fs.nc")
    fs = _fieldset({**{k: p2lib.W10[k] for k in ("U", "V", "W")}, "T": t_file})
    ck, forcing = _checkpointed(tmp_path, "bio", fs, B.bio_table(temperature_file=str(t_file)))
    _, forcing_off = _checkpointed(tmp_path, "off", fs, None)
    real = os.path.realpath(t_file)
    at = [n for n, e in enumerate(forcing) if e["path"] == real]
    assert at == [2] and forcing[2] == _entry(t_file), (at, forcing)
    assert forcing == forcing_off, (forcing, forcing_off)
    assert kio.kelp_run_clock(_resume(fs, ck)).step_next == 1
