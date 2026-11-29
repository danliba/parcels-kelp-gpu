"""P4a G3.3a resume_cross_checks (tolerances.yaml P4a.G3.3a; MERGE_SPEC v1.34 CK11 step (1b), OPEN-57 (a) (P3-AUDIT A3-3), decided D-104).

`resume_from_checkpoint` checks, after reading the file and before building the set, that the scratch checkpoint is consistent; each
failure is a ValueError naming the item:
  * L != floor(86400.0 / abs(dt))                                      -> names "lookahead";
  * next_id <= the largest particle_id of a non-FREE slot / of the queue / of Parcels' data  -> names "next_id";
  * an id twice among the non-FREE slots and the queue                  -> names "particle_id";
  * slot_state FREE with particle_id != -1, and the converse            -> names "slot_state" and "particle_id";
  * a soa member whose length is not capacity                           -> names the member (soa__<name>).
A correct checkpoint (and a byte-for-byte member copy of it) resumes. None of these can fail for a file the fork wrote correctly
(OPEN-57), so every case is a scratch copy of the checkpoint of _rl.ck_pset() (20 particles, capacity 30, 360 steps, ids 0..11 live
with id 3 RETIRED, ids 12..19 queued, next_id 20) with one member edited through numpy.savez (_rl.rewrite_npz).
"""
from pathlib import Path

import numpy as np
import pytest

import _rl
import p2lib
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

FREE = int(ri.SlotState.FREE)
DT = _rl.DT


def checkpoint(tmp_path):
    pset = _rl.ck_pset()
    return pset, Path(kio.write_checkpoint(pset, tmp_path / "ck.npz"))


def resume(path):
    with p2lib.kelp_env():
        return kio.resume_from_checkpoint(p2lib.shared_fieldset(), _rl.CK_CLASS, path)


def refused(tmp_path, path, name, replace):
    bad = tmp_path / f"{name}.npz"
    _rl.rewrite_npz(path, bad, replace=replace)
    with pytest.raises(ValueError) as e:
        resume(bad)
    return str(e.value)


def test_a_correct_checkpoint_and_a_member_for_member_copy_of_it_resume(tmp_path):
    pset, path = checkpoint(tmp_path)
    r = resume(path)
    assert kio.kelp_run_clock(r) == kio.kelp_run_clock(pset)
    same = tmp_path / "same.npz"
    _rl.rewrite_npz(path, same)
    assert kio.kelp_run_clock(resume(same)) == kio.kelp_run_clock(pset)


def test_the_lookahead_must_equal_floor_86400_over_abs_dt(tmp_path):
    _, path = checkpoint(tmp_path)
    m = _rl.npz_members(path)
    assert m["clock_i8"][3] == 72 == int(86400.0 // abs(float(m["clock_f8"][1])))
    for wrong in (71, 73, 0):
        i8 = m["clock_i8"].copy()
        i8[3] = wrong
        msg = refused(tmp_path, path, f"L{wrong}", {"clock_i8": i8})
        assert "lookahead" in msg.lower(), f"L = {wrong}: the item is not named: {msg}"


def _ids(m):
    live = m["soa__slot_state"] != FREE
    return m["soa__particle_id"][live], m["queue__particle_id"], m["pdata__particle_id"]


def test_next_id_must_exceed_every_id_of_the_slots_the_queue_and_parcels_data(tmp_path):
    _, path = checkpoint(tmp_path)
    m = _rl.npz_members(path)
    slot_ids, queue_ids, data_ids = _ids(m)
    assert int(m["clock_i8"][1]) == 20 and slot_ids.max() == 11 and queue_ids.max() == 19, (slot_ids, queue_ids)
    cases = {"slots": int(slot_ids.max()), "queue": int(queue_ids.max()), "data": int(data_ids.max())}
    for name, bad_next in cases.items():
        i8 = m["clock_i8"].copy()
        i8[1] = bad_next                                   # next_id == the largest id present: not strictly greater
        msg = refused(tmp_path, path, f"next_{name}", {"clock_i8": i8})
        assert "next_id" in msg, f"next_id = {bad_next} ({name}): the item is not named: {msg}"
    i8 = m["clock_i8"].copy()
    i8[1] = 0
    assert "next_id" in refused(tmp_path, path, "next_zero", {"clock_i8": i8})


def test_an_id_twice_among_the_non_free_slots_and_the_queue_is_refused(tmp_path):
    _, path = checkpoint(tmp_path)
    m = _rl.npz_members(path)
    live = np.flatnonzero(m["soa__slot_state"] != FREE)
    # (a) two non-FREE slots with the same id
    ids = m["soa__particle_id"].copy()
    ids[live[1]] = ids[live[0]]
    msg = refused(tmp_path, path, "dup_slots", {"soa__particle_id": ids})
    assert "particle_id" in msg, msg
    # (b) a queued id equal to a slot's id
    q = m["queue__particle_id"].copy()
    q[0] = m["soa__particle_id"][live[0]]
    msg = refused(tmp_path, path, "dup_queue", {"queue__particle_id": q})
    assert "particle_id" in msg, msg


def test_slot_state_free_if_and_only_if_particle_id_is_minus_one(tmp_path):
    _, path = checkpoint(tmp_path)
    m = _rl.npz_members(path)
    free = np.flatnonzero(m["soa__slot_state"] == FREE)
    live = np.flatnonzero(m["soa__slot_state"] != FREE)
    assert free.size > 0 and live.size > 0 and (m["soa__particle_id"][free] == -1).all()
    ids = m["soa__particle_id"].copy()
    # a FREE slot holding an id (50) that no other slot or queue entry uses, with next_id raised to 100: only the FREE rule is broken
    ids[free[0]] = 50
    i8 = m["clock_i8"].copy()
    i8[1] = 100
    msg = refused(tmp_path, path, "free_with_id", {"soa__particle_id": ids, "clock_i8": i8})
    assert "slot_state" in msg and "particle_id" in msg, msg
    ids = m["soa__particle_id"].copy()
    ids[live[0]] = -1                                     # a non-FREE slot without an id
    msg = refused(tmp_path, path, "live_without_id", {"soa__particle_id": ids})
    assert "slot_state" in msg and "particle_id" in msg, msg


@pytest.mark.parametrize("member", ["lon", "slot_state", "particle_id", "elem", "t_release"])
def test_a_soa_member_whose_length_is_not_capacity_is_refused_naming_it(tmp_path, member):
    _, path = checkpoint(tmp_path)
    m = _rl.npz_members(path)
    col = m[f"soa__{member}"]
    assert col.shape == (30,)
    for bad in (col[:-1], np.concatenate([col, col[:1]])):
        msg = refused(tmp_path, path, f"len_{member}_{bad.size}", {f"soa__{member}": bad})
        assert f"soa__{member}" in msg or member in msg, f"{member}, length {bad.size}: the item is not named: {msg}"
