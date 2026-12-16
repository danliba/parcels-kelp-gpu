"""G3.3 checkpoint_refusals (tolerances.yaml P3.G3.3 checkpoint_refusals; MERGE_SPEC v1.34 CK7, CK11): `resume_from_checkpoint` on W10.

The checkpoint is that of _rl.ck_pset() (20 particles, `age` float64 and `c32` float32 user Variables, capacity 30, 360 steps, 8 queued
particles; see test_g33_checkpoint_file.py). Asserted: the resumed set carries the saved state (SoA bytes in NEW arrays of the same
capacity, queue, clock, Parcels data, `_pos64`) and is on the KELP path at once (no record builds yet); the saved run config is used
although PARCELS_KELP_CONFIG names another one, PARCELS_KELP_CAPACITY is not read; the resumed set's first `execute` logs the C6 line with the
saved config and exactly one INFO line `KELP path: resumed from checkpoint <path> at step <step_next>`; each failed check raises
ValueError naming its item: another pclass (one Variable more, another dtype), a changed dt at the next execute, a mesh file with one
changed byte (names mesh_sha256) or another size, a missing mesh file, a fieldset with another record time (file_times), a saved
clock that fails R30 (t_run_start off the dt grid), version 2, a missing member. An identical copy of the mesh passed as `mesh_path`
is accepted.
"""
import shutil
from pathlib import Path

import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

DT = _rl.DT


def checkpoint(tmp_path, name="ck.npz"):
    pset = _rl.ck_pset()
    return pset, Path(kio.write_checkpoint(pset, tmp_path / name))


def resume(path, fieldset=None, pclass=None, **kw):
    with p2lib.kelp_env():
        return kio.resume_from_checkpoint(p2lib.shared_fieldset() if fieldset is None else fieldset,
                                          _rl.CK_CLASS if pclass is None else pclass, path, **kw)


# ---------------------------------------------------------------------------------------------- the resumed set
def test_resumed_set_carries_the_saved_state_and_is_on_the_kelp_path_at_once(tmp_path):
    pset, path = checkpoint(tmp_path)
    r = resume(path)
    assert kio.kelp_run_clock(r) == kio.kelp_run_clock(pset)
    a, b = ri.kelp_state(r), ri.kelp_state(pset)
    assert a.capacity == b.capacity == 30
    for f in p2lib.SOA_FIELDS:
        assert getattr(a, f) is not getattr(b, f), f"{f}: the resumed SoA shares an array with the original (must be a NEW SoA)"
        assert _rl.same_array(getattr(a, f), getattr(b, f)), f"SoA column {f} differs after the resume"
    qa, qb = kio.kelp_release_queue(r), kio.kelp_release_queue(pset)
    for f in ("particle_id", "lon", "lat", "z", "t_release"):
        assert _rl.same_array(getattr(qa, f), getattr(qb, f)), f
    assert list(r._data) == list(pset._data)
    for k in pset._data:
        assert _rl.same_array(r._data[k], pset._data[k]), f"Parcels data {k}"
    for k in "xyz":
        assert _rl.same_array(r._pos64[k], pset._pos64[k]), f"_pos64 {k}"
    assert ri.kelp_run_config(r) == ri.kelp_run_config(pset)
    assert kio.kelp_record_builds(r) == {}, "nothing built before the first step after the resume"


def test_saved_config_is_used_the_variables_are_not_read_and_the_log_lines(tmp_path):
    pset, path = checkpoint(tmp_path)
    # CL2 (a), D-260: the other file (never read on resume, CK7) differs from the saved config in the W pair without residual: FILE + FIXW with
    # any w_file, written by the default helper with explicit overrides (no parity helper); if it were read, the pair would be (FILE, FIXW)
    (tmp_path / "other").mkdir()
    other = p2lib.default_config(tmp_path / "other", w_source="file", w_file=str(tmp_path / "any_grid_W.nc"))
    saved_cfg = ri.kelp_run_config(pset)
    with p2lib.kelp_env(config=other), _rl.capacity_env(5), p2lib.capture_logs() as lines:
        r = kio.resume_from_checkpoint(p2lib.shared_fieldset(), _rl.CK_CLASS, path)
        _rl.run_steps(r, _rl.ck_kernels(), 2)
    assert ri.kelp_run_config(r) == saved_cfg and saved_cfg.w_surface.value == "fixw" and saved_cfg.w_source.value == "continuity", \
        "the saved pair must win over PARCELS_KELP_CONFIG (CK7)"
    clock = kio.kelp_run_clock(r)
    assert clock.step_next == 362 and clock.capacity == 30, "capacity comes from the file; PARCELS_KELP_CAPACITY is not read"
    resumed = [ln for ln in lines if ln.startswith("KELP path: resumed from checkpoint")]
    assert resumed == [f"KELP path: resumed from checkpoint {path} at step 360 device=cpu"], resumed
    c6 = [ln for ln in lines if ln.startswith("KELP path: mesh_path=")]
    assert len(c6) == 1 and "w_surface=fixw" in c6[0] and "w_source=continuity" in c6[0] and "w_source=file" not in c6[0], c6
    assert f"mesh_path={saved_cfg.mesh_path}" in c6[0]


def test_identical_copy_of_the_mesh_as_mesh_path_is_accepted(tmp_path):
    pset, path = checkpoint(tmp_path)
    copy = tmp_path / "mesh_copy.nc"
    shutil.copyfile(p2lib.PERU_MESH, copy)
    r = resume(path, mesh_path=copy)
    assert kio.kelp_run_clock(r) == kio.kelp_run_clock(pset)


# ---------------------------------------------------------------------------------------------- refusals
def test_other_pclass_is_refused_naming_the_variable(tmp_path):
    pset, path = checkpoint(tmp_path)
    more = _rl.CK_CLASS.add_variable(parcels.Variable("extra_var", dtype=np.float64, initial=0.0))
    with pytest.raises(ValueError) as e:
        resume(path, pclass=more)
    assert "extra_var" in str(e.value), str(e.value)
    other_dtype = parcels.Particle.add_variable([parcels.Variable("age", dtype=np.float32, initial=0.0),
                                                 parcels.Variable("c32", dtype=np.float32, initial=1.5)])
    with pytest.raises(ValueError) as e:
        resume(path, pclass=other_dtype)
    assert "age" in str(e.value), str(e.value)
    with pytest.raises(ValueError):
        resume(path, pclass=parcels.Particle)


def test_changed_dt_at_the_next_execute_is_refused(tmp_path):
    pset, path = checkpoint(tmp_path)
    r = resume(path)
    with p2lib.kelp_env(), pytest.raises(ValueError) as e:
        r.execute(_rl.ck_kernels(), dt=600.0, runtime=1200.0, verbose_progress=False)
    assert "dt" in str(e.value), str(e.value)
    assert kio.kelp_run_clock(r).step_next == 360


def test_mesh_with_one_changed_byte_is_refused_naming_mesh_sha256(tmp_path):
    pset, path = checkpoint(tmp_path)
    bad = tmp_path / "mesh_bad.nc"
    shutil.copyfile(p2lib.PERU_MESH, bad)
    with open(bad, "r+b") as f:
        size = bad.stat().st_size
        f.seek(size // 2)
        b = f.read(1)
        f.seek(size // 2)
        f.write(bytes([b[0] ^ 0x01]))
    assert bad.stat().st_size == Path(p2lib.PERU_MESH).stat().st_size
    with pytest.raises(ValueError) as e:
        resume(path, mesh_path=bad)
    assert "mesh_sha256" in str(e.value), str(e.value)


def test_mesh_of_another_size_or_missing_is_refused(tmp_path):
    pset, path = checkpoint(tmp_path)
    longer = tmp_path / "mesh_long.nc"
    shutil.copyfile(p2lib.PERU_MESH, longer)
    with open(longer, "ab") as f:
        f.write(b"\0")
    with pytest.raises(ValueError) as e:
        resume(path, mesh_path=longer)
    assert "size" in str(e.value).lower(), str(e.value)
    with pytest.raises(ValueError):
        resume(path, mesh_path=tmp_path / "no_such_mesh.nc")


def test_fieldset_with_another_record_time_is_refused_naming_file_times(tmp_path):
    pset, path = checkpoint(tmp_path)
    fs = _rl.make_fieldset_variant(shift_index=5, shift_s=1200)         # same length, spacing 87600 s / 85200 s: R30 holds
    with pytest.raises(ValueError) as e:
        resume(path, fieldset=fs)
    assert "file_times" in str(e.value), str(e.value)


def test_saved_clock_off_the_step_grid_is_refused_naming_r30(tmp_path):
    pset, path = checkpoint(tmp_path)
    bad = tmp_path / "grid.npz"
    z = _rl.npz_members(path)
    f8 = z["clock_f8"].copy()
    f8[0] = 600.0                                                       # t_run_start off the dt grid of record 0
    f8[2] = 600.0 + 360 * DT                                            # t kept consistent with step_next
    _rl.rewrite_npz(path, bad, replace={"clock_f8": f8})
    with pytest.raises(ValueError) as e:
        resume(bad)
    assert "R30" in str(e.value), str(e.value)


def test_version_2_and_a_missing_member_are_refused_at_resume(tmp_path):
    pset, path = checkpoint(tmp_path)
    v2 = tmp_path / "v2.npz"
    _rl.rewrite_npz(path, v2, meta_edit=lambda m: {**m, "version": 2})
    with pytest.raises(ValueError) as e:
        resume(v2)
    assert "version" in str(e.value).lower()
    miss = tmp_path / "miss.npz"
    _rl.rewrite_npz(path, miss, drop=["queue__lon"])
    with pytest.raises(ValueError) as e:
        resume(miss)
    assert "queue__lon" in str(e.value), str(e.value)
