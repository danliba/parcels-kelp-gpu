"""G3.3 checkpoint_roundtrip and checkpoint_refusals (tolerances.yaml P3.G3.3; MERGE_SPEC v1.34 CK1-CK6, CK9, CK10). Exact per
member; refusals boolean (ValueError naming its item / no partial file).

The set (tests/contract/runloop/_rl.py ck_pset): the default Particle plus a float64 user Variable `age` and a float32 user Variable
`c32`, 12 particles at t = 0 and 8 queued for day 6, capacity 30 (PARCELS_KELP_CAPACITY), 360 steps (5 days) of dt 1200 s on W10;
id 3 deleted in step 1 (its slot RETIRED), 18 slots FREE, ids 12..19 in the release queue.
  CK1   write on a set that never ran raises ValueError; after 360 steps the file holds step_next 360.
  CK2   every SoA column of every slot (FREE and RETIRED included) bitwise, capacity, dtypes.
  CK3   the queue, in order, with the float64 release values.
  CK4/5 clock_f8 = (t_run_start, dt, t), clock_i8 = (step_next, next_id, capacity, L), file_times.
  CK6   every array of Parcels' data by name / dtype / shape / order, `_pos64`; object dtype refused naming the variable.
  CK9   format string, version, created_utc, parcels_version, parcels_fork_commit; version 2 / another format raises at read.
  CK10  exactly the member list, uncompressed, no pickle; suffix ".npz"; existing path refused unless overwrite; an `os.replace`
        that fails leaves no file under the final name and an existing checkpoint unchanged; missing member / wrong dtype or
        length raise at read naming the member.
"""
import datetime
import json
import os
import re
import zipfile
from pathlib import Path

import numpy as np
import pytest

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

SOA = p2lib.SOA_FIELDS
DT = _rl.DT


def written(tmp_path, name="ck.npz"):
    pset = _rl.ck_pset()
    path = kio.write_checkpoint(pset, tmp_path / name)
    return pset, Path(path)


def members_expected(pset):
    names = ["meta", "clock_f8", "clock_i8", "file_times"]
    names += [f"soa__{f}" for f in SOA]
    names += [f"queue__{f}" for f in ("particle_id", "lon", "lat", "z", "t_release")]
    names += [f"pdata__{k}" for k in pset._data]
    names += ["pos64__x", "pos64__y", "pos64__z"]
    return names


# ---------------------------------------------------------------------------------------------- CK1
def test_ck1_write_on_a_set_that_never_ran_raises(tmp_path):
    pset = _rl.ck_fresh_set()
    with pytest.raises(ValueError):
        kio.write_checkpoint(pset, tmp_path / "never.npz")
    assert not (tmp_path / "never.npz").exists()


def test_ck1_step_next_is_360_after_five_days(tmp_path):
    pset, path = written(tmp_path)
    assert path.suffix == ".npz" and path.exists()
    ck = kio.read_checkpoint(path)
    assert ck.clock.step_next == 360 and ck.clock.t == 432000.0 and ck.clock.dt == DT
    assert np.load(path, allow_pickle=False)["clock_i8"][0] == 360


# ---------------------------------------------------------------------------------------------- CK2
def test_ck2_soa_every_slot_bitwise(tmp_path):
    pset, path = written(tmp_path)
    ck = kio.read_checkpoint(path)
    soa = ri.kelp_state(pset)
    assert ck.soa.capacity == soa.capacity == 30
    for f in SOA:
        a = getattr(ck.soa, f)
        assert a.dtype == _rl.SOA_DTYPES[f], f"{f}: dtype {a.dtype}"
        assert _rl.same_array(a, getattr(soa, f)), f"SoA column {f} is not bitwise equal after the round trip"
    states = ck.soa.slot_state
    assert int((states == ri.SlotState.FREE).sum()) == 18 and int((states == ri.SlotState.RETIRED).sum()) == 1, \
        "the test set must hold FREE and RETIRED slots (18 FREE, 1 RETIRED)"
    # the written arrays are the stored ones: a member of the file read directly
    z = np.load(path, allow_pickle=False)
    for f in SOA:
        assert _rl.same_array(z[f"soa__{f}"], getattr(soa, f))


def test_ck2_a_nan_payload_survives(tmp_path):
    """A NaN with a non-default payload in a FREE slot's lon comes back bit for bit (CK2: bytes unchanged)."""
    pset = _rl.ck_pset()
    soa = ri.kelp_state(pset)
    free_slots = np.flatnonzero(soa.slot_state == ri.SlotState.FREE)
    assert free_slots.size > 0, "the test set at capacity 30 must hold FREE slots (is PARCELS_KELP_CAPACITY honoured?)"
    free = int(free_slots[0])
    saved = soa.lon[free]
    payload = np.array([0x7FF8000000001234], dtype=np.int64).view(np.float64)[0]
    soa.lon[free] = payload
    try:
        path = kio.write_checkpoint(pset, tmp_path / "nan.npz")
        got = kio.read_checkpoint(path).soa.lon
    finally:
        soa.lon[free] = saved
    assert got[[free]].view(np.int64)[0] == 0x7FF8000000001234


# ---------------------------------------------------------------------------------------------- CK3
def test_ck3_queue_in_order_with_float64_values(tmp_path):
    pset, path = written(tmp_path)
    ck = kio.read_checkpoint(path)
    lon, lat, z, t = _rl.ck_positions()
    assert ck.queue.particle_id.tolist() == list(range(12, 20))
    assert _rl.bits(ck.queue.lon) == _rl.bits(lon[12:]) and _rl.bits(ck.queue.lat) == _rl.bits(lat[12:])
    assert _rl.bits(ck.queue.z) == _rl.bits(z[12:]) and ck.queue.t_release.tolist() == [6 * _rl.DAY] * 8
    q = kio.kelp_release_queue(pset)
    for f in ("particle_id", "lon", "lat", "z", "t_release"):
        assert _rl.same_array(getattr(ck.queue, f), getattr(q, f)), f


# ---------------------------------------------------------------------------------------------- CK4 / CK5
def test_ck4_ck5_clock_ids_and_file_times(tmp_path):
    pset, path = written(tmp_path)
    ck = kio.read_checkpoint(path)
    assert ck.clock == kio.kelp_run_clock(pset)
    c = ck.clock
    assert (c.t_run_start, c.dt, c.t, c.step_next, c.next_id, c.capacity, c.lookahead_steps) == \
        (0.0, DT, 432000.0, 360, 20, 30, 72)
    z = np.load(path, allow_pickle=False)
    assert z["clock_f8"].dtype == np.float64 and z["clock_f8"].tolist() == [0.0, DT, 432000.0]
    assert z["clock_i8"].dtype == np.int64 and z["clock_i8"].tolist() == [360, 20, 30, 72]
    assert z["file_times"].dtype == np.float64 and z["file_times"].tolist() == p2lib.W10_TIMES.tolist()
    assert ck.file_times.tolist() == p2lib.W10_TIMES.tolist()


# ---------------------------------------------------------------------------------------------- CK6
def test_ck6_particle_data_pos64_and_pclass_variables(tmp_path):
    pset, path = written(tmp_path)
    ck = kio.read_checkpoint(path)
    assert list(ck.particle_data) == list(pset._data), "Parcels' order of the particle-data arrays"
    for k, v in pset._data.items():
        got = ck.particle_data[k]
        assert got.dtype == v.dtype and got.shape == v.shape, f"{k}: {got.dtype}{got.shape} vs {v.dtype}{v.shape}"
        assert _rl.same_array(got, v), f"particle data {k} differs after the round trip"
    assert ck.particle_data["age"].dtype == np.float64 and ck.particle_data["c32"].dtype == np.float32
    ids = ck.particle_data["particle_id"]
    i0 = int(np.flatnonzero(ids == 0)[0])
    assert ck.particle_data["age"][i0] == 360 * DT and ck.particle_data["c32"][i0] == np.float32(1.5 + 360 * 0.25)
    assert set(ck.pos64) == {"x", "y", "z"}
    for k in "xyz":
        assert ck.pos64[k].dtype == np.float64 and _rl.same_array(ck.pos64[k], pset._pos64[k])
    names = [v[0] for v in ck.meta["pclass_variables"]]
    assert names == [v.name for v in _rl.CK_CLASS.variables]
    assert [bool(v[2]) for v in ck.meta["pclass_variables"]] == [v.to_write is not False for v in _rl.CK_CLASS.variables]


def test_ck6_object_dtype_is_refused_naming_the_variable(tmp_path):
    pclass = parcels.Particle.add_variable(parcels.Variable("tag", dtype=object, initial="a", to_write=False))
    pset = _rl.make_set(p2lib.shared_fieldset(), *_rl.positions(0, 3), pclass=pclass)
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
    with pytest.raises(ValueError) as e:
        kio.write_checkpoint(pset, tmp_path / "obj.npz")
    assert "tag" in str(e.value), str(e.value)
    assert not (tmp_path / "obj.npz").exists()


# ---------------------------------------------------------------------------------------------- CK9
def test_ck9_provenance_fields(tmp_path):
    pset, path = written(tmp_path)
    meta = kio.read_checkpoint(path).meta
    assert meta["format"] == "parcels-kelp-checkpoint" and meta["version"] == 1 and isinstance(meta["version"], int)
    created = meta["created_utc"]
    assert isinstance(created, str) and created.endswith("Z"), created
    datetime.datetime.fromisoformat(created[:-1] + "+00:00")
    assert meta["parcels_version"] == parcels.__version__
    commit = meta["parcels_fork_commit"]
    assert re.fullmatch(r"[0-9a-f]{40}(-dirty)?|unknown", commit), commit
    cfg = meta["config"]
    for k in ("mesh_path", "w_source", "w_surface", "w_file", "on_exhausted"):
        assert k in cfg, k
    assert (cfg["w_source"], cfg["w_surface"], cfg["w_file"], cfg["on_exhausted"]) == ("continuity", "residual", None, "stop")
    for k in ("mesh_source", "mesh_sha256", "mesh_size", "fieldset_sources", "pclass_variables", "members"):
        assert k in meta, k


def test_ck9_read_refuses_version_2_and_another_format(tmp_path):
    pset, path = written(tmp_path)
    v2 = tmp_path / "v2.npz"
    _rl.rewrite_npz(path, v2, meta_edit=lambda m: {**m, "version": 2})
    with pytest.raises(ValueError) as e:
        kio.read_checkpoint(v2)
    assert "version" in str(e.value).lower(), str(e.value)
    other = tmp_path / "fmt.npz"
    _rl.rewrite_npz(path, other, meta_edit=lambda m: {**m, "format": "something-else"})
    with pytest.raises(ValueError) as e:
        kio.read_checkpoint(other)
    assert "format" in str(e.value).lower(), str(e.value)


# ---------------------------------------------------------------------------------------------- CK10
def test_ck10_exactly_the_members_of_the_contract_uncompressed_no_pickle(tmp_path):
    pset, path = written(tmp_path)
    z = np.load(path, allow_pickle=False)
    assert sorted(z.files) == sorted(members_expected(pset))
    with zipfile.ZipFile(path) as zf:
        assert {i.compress_type for i in zf.infolist()} == {zipfile.ZIP_STORED}, "the file must be uncompressed (numpy.savez)"
    meta = z["meta"]
    assert meta.shape == () and meta.dtype.kind == "U"
    decoded = json.loads(str(meta))
    assert sorted(set(decoded["members"]) - {"meta"}) == sorted(set(z.files) - {"meta"})
    for f in SOA:
        assert z[f"soa__{f}"].dtype == _rl.SOA_DTYPES[f] and z[f"soa__{f}"].shape == (30,)
    for k in z.files:
        assert z[k].dtype != object, f"{k} is an object array"


def test_ck10_suffix_must_be_npz(tmp_path):
    pset = _rl.ck_pset()
    for name in ("ck.dat", "ck", "ck.npy", "ck.npz.tmp"):
        with pytest.raises(ValueError) as e:
            kio.write_checkpoint(pset, tmp_path / name)
        assert ".npz" in str(e.value), (name, str(e.value))
        assert not (tmp_path / name).exists()


def test_ck10_existing_path_refused_unless_overwrite(tmp_path):
    pset, path = written(tmp_path)
    first = path.read_bytes()
    with pytest.raises(ValueError):
        kio.write_checkpoint(pset, path)
    assert path.read_bytes() == first, "a refused write changed the existing file"
    out = kio.write_checkpoint(pset, path, overwrite=True)
    assert Path(out) == path and kio.read_checkpoint(path).clock.step_next == 360


def test_ck10_failing_replace_leaves_no_file_and_an_existing_checkpoint_unchanged(tmp_path, monkeypatch):
    pset = _rl.ck_pset()
    new = tmp_path / "new.npz"
    real = os.replace

    def boom(src, dst, *a, **k):
        raise OSError("planted failure of os.replace")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(Exception):
        kio.write_checkpoint(pset, new)
    assert not new.exists(), "a file under the final name exists after a failed os.replace (the write is not atomic)"
    monkeypatch.setattr(os, "replace", real)
    path = kio.write_checkpoint(pset, tmp_path / "old.npz")
    before = Path(path).read_bytes()
    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(Exception):
        kio.write_checkpoint(pset, path, overwrite=True)
    assert Path(path).read_bytes() == before, "an existing checkpoint changed after a failed os.replace"


def test_ck10_read_refuses_a_missing_member_and_a_wrong_dtype_or_length_naming_it(tmp_path):
    pset, path = written(tmp_path)
    miss = tmp_path / "miss.npz"
    _rl.rewrite_npz(path, miss, drop=["soa__lon"])
    with pytest.raises(ValueError) as e:
        kio.read_checkpoint(miss)
    assert "soa__lon" in str(e.value), str(e.value)
    short = tmp_path / "short.npz"
    _rl.rewrite_npz(path, short, replace={"clock_i8": np.array([360, 20, 30], dtype=np.int64)})
    with pytest.raises(ValueError) as e:
        kio.read_checkpoint(short)
    assert "clock_i8" in str(e.value), str(e.value)
    wrong = tmp_path / "wrong.npz"
    _rl.rewrite_npz(path, wrong, replace={"soa__kelp_status": np.zeros(30, dtype=np.int32)})
    with pytest.raises(ValueError) as e:
        kio.read_checkpoint(wrong)
    assert "soa__kelp_status" in str(e.value), str(e.value)
