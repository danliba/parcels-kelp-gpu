"""G3.1 slot_independence (tolerances.yaml P3.G3.1 slot_independence; MERGE_SPEC v1.33 SL10, v1.14 I1, I5, v1.39 O4, O5). Exact:
abs 0, rel 0, floats compared by bit pattern, keyed by particle_id (never by slot).

The SL8 scenario in 6 daily execute calls (ParticleFile per call, outputdt 21600 s, a user kernel recording the live slots by id at
every step) at capacity 350 (slots are reused) and at capacity 700 (650 particles: no reuse). Asserted:
  * at every one of the 432 steps, every id present in both runs has bitwise equal lon, lat, z, t_release, kelp_status,
    failure_reason, slot_state and state (elem is a hint and excluded, v1.13 ST7); the capacity-350 run holds no id the
    capacity-700 run lacks (the 700 run never frees a slot);
  * the Parcels-visible values (x, y, z, t, state, age, particle_id) of the particles each user kernel call sees are equal;
  * the six output files are equal row group by row group (row set and row order, O4 / O5), column by column;
  * the 700 run reuses no slot (each slot held at most one id) and the 350 run reuses slots (otherwise the test says nothing).
"""
import numpy as np

import _rl
import p2lib

DAILY_FILES = 6


def test_every_step_every_id_is_bitwise_equal_between_capacity_350_and_700():
    a, b = _rl.sl8_daily(350), _rl.sl8_daily(700)
    ha, hb = a["hook"], b["hook"]
    assert len(ha) == len(hb) == 432
    bad = []
    n_compared = 0
    for n, (ra, rb) in enumerate(zip(ha, hb)):
        ida, idb = ra["ids"], rb["ids"]
        missing = np.setdiff1d(ida, idb)
        assert missing.size == 0, f"step {n}: ids {missing[:5].tolist()} are in the capacity-350 run only"
        pos = np.searchsorted(idb, ida)
        for f in _rl.COLS_HOOK:
            n_compared += ida.size
            if not _rl.same_array(ra["cols"][f], rb["cols"][f][pos]):
                bad.append((n, f))
    assert not bad, f"per-id SoA columns differ between the two capacities (step, column): {bad[:6]}"
    assert n_compared > 432 * 100, "far fewer values compared than expected"


def test_parcels_visible_values_are_equal_every_step():
    a, b = _rl.sl8_daily(350), _rl.sl8_daily(700)
    bad = []
    for n, (ra, rb) in enumerate(zip(a["hook"], b["hook"])):
        for k in ra["vis"]:
            if not _rl.same_array(ra["vis"][k], rb["vis"][k]):
                bad.append((n, k))
    assert not bad, f"Parcels-visible values differ between capacities (step, variable): {bad[:6]}"
    assert len(a["hook"]) == 432


def test_output_files_equal_row_group_by_row_group():
    a, b = _rl.sl8_daily(350), _rl.sl8_daily(700)
    assert len(a["files"]) == len(b["files"]) == DAILY_FILES
    total_rows = 0
    for d, (fa, fb) in enumerate(zip(a["files"], b["files"])):
        sa, ga = _rl.read_groups(fa)
        sb, gb = _rl.read_groups(fb)
        assert sa == sb, f"day {d}: schema differs {sa} vs {sb}"
        assert len(ga) == len(gb) and len(ga) > 0, f"day {d}: row groups {len(ga)} vs {len(gb)}"
        for i, (x, y) in enumerate(zip(ga, gb)):
            why = _rl.groups_equal(x, y)
            assert why is None, f"day {d} write {i}: {why}"
            assert x["particle_id"].tolist() == sorted(x["particle_id"].tolist()), "O5: ids ascending within a write"
            total_rows += len(x["particle_id"])
    assert total_rows > 0
    cols = [n for n, _ in sa]
    assert "kelp_status" in cols and "failure_reason" in cols, f"KELP-path columns missing (O2 (2)): {cols}"


def test_capacity_700_reuses_no_slot_and_capacity_350_does():
    a, b = _rl.sl8_daily(350), _rl.sl8_daily(700)
    for run, name in ((a, "350"), (b, "700")):
        held = {}
        for bd in run["boundary"]:
            for p, i in enumerate(bd["snap"]["particle_id"]):
                if i >= 0:
                    held.setdefault(p, set()).add(int(i))
        multi = [p for p, s in held.items() if len(s) > 1]
        if name == "700":
            assert not multi, f"slots that held more than one id at capacity 700: {multi[:5]}"
        else:
            assert multi, "capacity 350 never reused a slot at the segment boundaries (the scenario must force reuse)"
    assert b["boundary"][-1]["capacity"] == 700 and a["boundary"][-1]["capacity"] == 350
