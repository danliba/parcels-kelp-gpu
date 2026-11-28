"""G3.1 slot_stability (tolerances.yaml P3.G3.1 slot_stability; MERGE_SPEC v1.33 SL8 (1)-(4), SL9). Exact (abs 0, rel 0).

The SL8 scenario on W10 (continuity + residual): 100 particles per day at days 0..5 (ids 0..599, one set), one `add` of 50
particles released at day 4 between execute calls at day 3 (ids 600..649), capacity 350 (PARCELS_KELP_CAPACITY), lifetime 2 days
(user `age` Variable and a Delete kernel), dt 1200 s. Two observation grains:
  * stepwise: one execute call per step (432), the SoA read through kelp_state between the calls (exact step boundaries);
  * daily: 6 execute calls of 72 steps with a user kernel that reads the SoA at EVERY step (mid-step, after the KELP step)
    and the six segment boundaries (the form the contract text describes).
Asserted at every observation: (1) each of the ten SoA arrays is the same object with the same data pointer and length 350, with
its dtype of v1.13 ST1-ST8; (2) a particle keeps one slot from its release write until that slot is freed; (3) a freed slot's
next particle has an id that no slot has held before (ids are never reused; see the task report question on the wording "larger
than every id assigned before"); (4) the scenario never permutes the SoA (follows from (2)); SL9: `pset._data` keeps stock
semantics and holds every particle of the set, queued ones included, with t = release time for them.
"""
import numpy as np

import _rl
import p2lib
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri

CAP = 350
DT, DAY = _rl.DT, _rl.DAY


def _arrays_stable(first, others):
    bad = []
    for i, o in enumerate(others):
        for f in p2lib.SOA_FIELDS:
            if o["arrs"][f] is not first["arrs"][f]:
                bad.append((i, f, "object"))
            if o["ptr"][f] != first["ptr"][f]:
                bad.append((i, f, "pointer"))
            if o["length"][f] != CAP:
                bad.append((i, f, f"length {o['length'][f]}"))
            if o["arrs"][f].dtype != _rl.SOA_DTYPES[f]:
                bad.append((i, f, f"dtype {o['arrs'][f].dtype}"))
    return bad


def _slot_history(snaps):
    """(violations of (2), violations of (3)) over a list of SoA snapshots (dicts of copies)."""
    where = {}                      # id -> slot while present
    seen_ids = set()                # every id that was ever in a slot
    bad2, bad3 = [], []
    for n, s in enumerate(snaps):
        ids = s["particle_id"]
        now = {int(i): p for p, i in enumerate(ids) if i >= 0}
        assert len(now) == int((ids >= 0).sum()), f"step {n}: an id is held by two slots"
        for i, p in now.items():
            if i in where and where[i] != p:
                bad2.append((n, i, where[i], p))
            if i not in where and i in seen_ids:
                bad3.append((n, i, p))                       # an id that left its slot came back (never reused)
        seen_ids.update(now)
        where = now
    return bad2, bad3


def test_sl8_stepwise_arrays_are_the_same_objects_with_the_same_pointers():
    res = _rl.sl8_stepwise(CAP)
    obs = res["obs"]
    first = obs[0]
    assert first["capacity"] == CAP and first["clock"].capacity == CAP
    bad = _arrays_stable(first, obs[1:] + [res["before_add"], res["after_add"]])
    assert not bad, f"array object / pointer / length / dtype changed (observation, field, what): {bad[:5]}"


def test_sl8_stepwise_a_particle_keeps_its_slot_and_ids_are_never_reused():
    res = _rl.sl8_stepwise(CAP)
    snaps = [o["snap"] for o in res["obs"]]
    assert len(snaps) == 432
    bad2, bad3 = _slot_history(snaps)
    assert not bad2, f"a particle changed its slot (step, id, old slot, new slot): {bad2[:5]}"
    assert not bad3, f"an id came back into a slot after it had left (step, id, slot): {bad3[:5]}"
    ever = set()
    for s in snaps:
        ever.update(int(i) for i in s["particle_id"] if i >= 0)
    assert ever == set(range(650)), "every one of the 650 particles had a slot at some point"


def test_sl8_stepwise_peak_occupancy_is_the_capacity():
    res = _rl.sl8_stepwise(CAP)
    occ = [int((o["snap"]["slot_state"] != ri.SlotState.FREE).sum()) for o in res["obs"]]
    assert max(occ) == CAP, "peak live + PENDING + not-yet-swept RETIRED slots at day 3 equals the capacity (SL8)"
    assert res["obs"][-1]["clock"].step_next == 432


def test_sl8_add_between_execute_calls_moves_nothing():
    res = _rl.sl8_stepwise(CAP)
    b, a = res["before_add"], res["after_add"]
    assert all(_rl.same_array(b["snap"][f], a["snap"][f]) for f in b["snap"]), "add changed a slot"
    assert _arrays_stable(b, [a]) == []
    assert a["n_data"] == b["n_data"] + 50
    assert a["clock"].next_id == 650 and b["clock"].next_id == 600
    assert a["queue"].particle_id.size == b["queue"].particle_id.size + 50


def test_sl8_daily_hook_every_step_pointers_and_slots():
    """Mid-step observation (the user-kernel hook of the daily run) at every step and at the segment boundaries."""
    res = _rl.sl8_daily(CAP)
    hook = res["hook"]
    assert len(hook) == 432
    bnd = res["boundary"]
    assert [b["clock"].step_next for b in bnd] == [72, 144, 216, 288, 360, 432]
    assert _arrays_stable(bnd[0], bnd[1:]) == []
    # (2)/(3) on the boundary snapshots (a coarser history than the stepwise run, same rules)
    bad2, bad3 = _slot_history([b["snap"] for b in bnd])
    assert not bad2 and not bad3, (bad2[:3], bad3[:3])
    # the live set seen by the hook at step n is a subset of the ids ever written; ids never exceed 649
    seen = set()
    for r in hook:
        seen.update(r["ids"].tolist())
        assert len(set(r["ids"].tolist())) == len(r["ids"]), "a duplicate id in the SoA"
    assert max(seen) == 649 and len(seen) == 650


def test_sl9_pset_data_holds_every_particle_with_stock_semantics():
    res = _rl.sl8_stepwise(CAP)
    # after add at day 3: 600 particles of the set less the deleted ones (days 0, 1 particles: 200) plus 50 added
    ids = res["pset_ids_after_add"]
    assert ids.tolist() == sorted(ids.tolist()), "Parcels' data keeps creation order with deletions removed (SL9, O5)"
    assert set(range(200, 600)) <= set(ids.tolist()) and set(range(600)) - set(ids.tolist()) == set(range(200))
    assert ids.size == 450, "queued particles stay in Parcels' data (day 4 and 5 particles and the 50 added included)"


def test_sl9_queued_particles_have_their_release_time_as_parcels_t(tmp_path):
    fs = p2lib.shared_fieldset()
    lon, lat, z = _rl.positions(0, 4)
    pset = _rl.make_set(fs, lon, lat, z, [0.0, 0.0, 2 * DAY, 3 * DAY])
    with _rl.run_env(tmp_path):
        _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 5)
        clock = kio.kelp_run_clock(pset)
        q = kio.kelp_release_queue(pset)
    assert len(pset) == 4, "queued particles stay in Parcels' data (SL9)"
    t = np.asarray(pset._data["t"])
    assert t[:2].tolist() == [5 * DT, 5 * DT] and clock.t == 5 * DT
    assert t[2:].tolist() == [2 * DAY, 3 * DAY], "a queued particle's Parcels t is its release time"
    assert q.particle_id.tolist() == [2, 3]
