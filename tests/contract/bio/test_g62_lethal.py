"""G6.2 lethal temperature with an exposure time (tolerances.yaml P6.G6.2 lethal_counter; MERGE_SPEC v1.87 LT1-LT6, v1.84
BC1 (D_steps conversion), v1.83 BS5, BS8). DRAFT (P6-T2a2), not frozen.

CPU twin `bio_apply` at the function level, every other process neutral unless a test says otherwise. Expected counters,
death steps and codes are written out from the contract's rules in the tests (plain Python), never from the fork.

TEST INPUTS (recorded): dt 1200 s; limits (cold, warm) = (10.0, 25.0) degC (float32-exact, so a T equal to a limit is
exactly representable in the float32 tracer); T values 5, 10, 15, 25, 30 and the float32 neighbours of 10 and 25;
exposure D = 100 h (never reached in 100 steps), 0 h, 1 h (D_steps 3); class tests: age bound 2 d (144 steps at 1200 s),
length bound 2.5 mm, limits cold (5, 12), warm (25, 30); larvae at the middle of distinct levels of the deepest column
(T by level, rewritten in place each step).
"""
from __future__ import annotations

import numpy as np

import parcels.gpu.bio.interfaces as bi
import _biolib as B

DT = 1200.0
COLD, WARM = 10.0, 25.0
BELOW_COLD = float(np.nextafter(np.float32(COLD), np.float32(-np.inf)))
ABOVE_WARM = float(np.nextafter(np.float32(WARM), np.float32(np.inf)))


def _rig(n, st, length0=1.0, age=0, dt=DT, stage=2):
    j, i = B.columns()["deep"]
    z = B.level_z(np.arange(n))
    lv = B.Larvae.in_column(j, i, z, B.make_bsoa(n, stage=stage, length=length0, age=age))
    field = B.empty_temp_field()
    B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
    run = B.Run(st, dt, lv, tracer=bi.RecordTracer(0, field))
    return j, i, field, lv, run


def _drive(run, field, j, i, seqs):
    """seqs (n_steps, n) float: T of larva q (level q) at each step; yields a snapshot after each step."""
    out = []
    for step, row in enumerate(seqs):
        B.set_levels(field, np.arange(len(row)), row)
        run.step(step)
        out.append(B.snapshot(run.lv))
    return out


def _lethal(**over):
    base = dict(lethal_class_by="none", lethal_class_bounds=(), lethal_cold_degc=(COLD,), lethal_warm_degc=(WARM,),
                lethal_exposure_hours=100.0, growth_c1_mm_per_day=0.0, growth_c2_mm_per_day_per_degc=0.0,
                growth_t_thres_degc=10.0)
    base.update(over)
    return B.settings(**base)


def test_lt2_counter_with_reset_and_limits_inside(record_property):
    """P6.G6.2 lethal_counter (exact): LT1 a value equal to a limit is inside, one float32 ulp beyond is outside; LT2
    counter: outside -> n + 1, inside -> 0 (sequence outside, outside, inside, outside gives 1, 2, 0, 1), on both sides;
    100 steps of random T; no death (D = 100 h, D_steps = 300)."""
    assert B.entry_is_exact("lethal_counter")
    j_n = 12
    st = _lethal()
    j, i, field, lv, run = _rig(j_n, st)
    assert run.constants.d_steps == 300
    rng = np.random.default_rng(6203)
    pool = np.array([5.0, COLD, 15.0, WARM, 30.0, BELOW_COLD, ABOVE_WARM])
    seqs = np.zeros((100, j_n))
    seqs[:4, 0] = (5, 5, 15, 5)                 # cold side: 1, 2, 0, 1
    seqs[:4, 1] = (30, 30, 15, 30)              # warm side: 1, 2, 0, 1
    seqs[:, 2] = COLD
    seqs[:, 3] = WARM
    seqs[:, 4] = BELOW_COLD
    seqs[:, 5] = ABOVE_WARM
    seqs[:, 6:] = rng.choice(pool, size=(100, j_n - 6))
    seqs[4:, :2] = 15.0
    snaps = _drive(run, field, j, i, seqs)
    t32 = seqs.astype(np.float32).astype(np.float64)
    out = (t32 < COLD) | (t32 > WARM)
    ref = np.zeros(j_n, np.int64)
    for s, snap in enumerate(snaps):
        ref = np.where(out[s], ref + 1, 0)
        assert np.array_equal(snap["out"].astype(np.int64), ref), f"step {s}: counters {snap['out']} != {ref}"
        assert (snap["status"] == B.ALIVE).all() and (snap["stage"] > 0).all()
    assert [int(x["out"][0]) for x in snaps[:4]] == [1, 2, 0, 1]
    assert [int(x["out"][1]) for x in snaps[:4]] == [1, 2, 0, 1]
    assert all(int(x["out"][2]) == 0 and int(x["out"][3]) == 0 for x in snaps), "T == limit is inside"
    assert int(snaps[0]["out"][4]) == 1 and int(snaps[0]["out"][5]) == 1, "one float32 ulp beyond a limit is outside"
    record_property("steps", 100)


def test_lt3_zero_exposure_kills_at_the_first_outside_step_and_lt5_death_state():
    """LT3 D = 0 (D_steps 0): death in the first step found outside (n = 1 >= 0); LT5: kelp_status DEAD 5 (BS5),
    failure_reason NONE, bio_cause 1, bio_stage 0, B returns at once: z bitwise the post-kinematic z, no growth, no
    migration, no mixing; the age was incremented (BS8 (2)); afterwards nothing changes for 10 more steps (BS2)."""
    st = _lethal(lethal_exposure_hours=0.0, growth_c1_mm_per_day=10.0, vmax_m_per_s=1.0e3, kz_constant_m2_per_s=0.5)
    j, i, field, lv, run = _rig(3, st, length0=1.0, stage=3)
    assert run.constants.d_steps == 0
    z0 = lv.z.copy()
    B.set_levels(field, np.arange(3), [15.0, 5.0, 30.0])
    run.step(0)
    s = B.snapshot(lv)
    assert list(s["status"]) == [B.ALIVE, B.DEAD, B.DEAD]
    assert list(s["cause"]) == [0, 1, 1] and list(s["stage"])[1:] == [0, 0]
    assert list(s["reason"]) == [0, 0, 0]
    assert list(s["age"]) == [1, 1, 1], "BS8 (2): the age is counted in the death step"
    assert B.same_bits(s["z"][1:], z0[1:]), "LT5: a killed larva's z is the post-kinematic z bitwise"
    assert B.same_bits(s["length"][1:], np.array([1.0, 1.0])), "LT5: no growth in the death step"
    assert s["length"][0] > 1.0 and s["z"][0] != z0[0], "the living larva grew and was moved / mixed"
    for step in range(1, 11):
        run.step(step)
        t = B.snapshot(lv)
        for key in ("z", "status", "reason", "stage", "cause", "age", "length", "out", "stage_steps"):
            assert B.same_bits(t[key][1:], s[key][1:]), f"step {step}: dead larva changed {key}"


def test_lt3_exposure_k_steps_survive_two_then_inside_dies_at_third_consecutive():
    """LT3: D = 1 h at dt 1200 s -> D_steps = 3: death at the third CONSECUTIVE outside step; a larva that is outside
    for two steps and then inside survives (counter back to 0). Death step, cause (1), counter value at death (3)."""
    st = _lethal(lethal_exposure_hours=1.0)
    j, i, field, lv, run = _rig(4, st)
    assert run.constants.d_steps == 3
    o, n_ = 5.0, 15.0
    # larva 0: out out out -> dies at step 2;  larva 1: out out in out out out -> dies at step 5
    # larva 2: out out in out out in ... never dies;  larva 3: always inside
    seq = {0: [o, o, o, n_, n_, n_], 1: [o, o, n_, o, o, o], 2: [o, o, n_, o, o, n_], 3: [n_] * 6}
    seqs = np.array([[seq[q][s] for q in range(4)] for s in range(6)], float)
    snaps = _drive(run, field, j, i, seqs)
    dead_step = {q: next((s for s, x in enumerate(snaps) if x["status"][q] == B.DEAD), None) for q in range(4)}
    assert dead_step == {0: 2, 1: 5, 2: None, 3: None}, dead_step
    assert int(snaps[2]["out"][0]) == 3 and int(snaps[2]["cause"][0]) == 1 and int(snaps[2]["stage"][0]) == 0
    assert [int(x["out"][2]) for x in snaps] == [1, 2, 0, 1, 2, 0], "survives two outside steps followed by an inside step"
    assert int(snaps[5]["age"][1]) == 6 and int(snaps[5]["age"][0]) == 3, "the age stops at death"


def test_lt4_class_by_age_uses_the_age_after_the_increment():
    """LT4: lethal_class_by "age", bounds [2 d] (144 steps at dt 1200 s, BC1), cold (5, 12), warm (25, 30), D = 0, T = 8
    always: class 0 (cold 5): inside; class 1 (cold 12): outside -> death. The class counts the bounds with age >= b_i,
    the age evaluated AFTER the step's increment: a larva whose age after the increment is 143 uses class 0, at 144
    class 1."""
    st = _lethal(lethal_class_by="age", lethal_class_bounds=(2.0,), lethal_cold_degc=(5.0, 12.0),
                 lethal_warm_degc=(25.0, 30.0), lethal_exposure_hours=0.0)
    j, i, field, lv, run = _rig(3, st, age=np.array([142, 141, 150], np.int32))
    assert list(run.constants.lethal_bounds) == [144.0] and run.constants.lethal_class_mode == 1
    B.set_levels(field, np.arange(3), [8.0] * 3)
    died = {}
    for step in range(4):
        run.step(step)
        for q in range(3):
            if q not in died and lv.status[q] == B.DEAD:
                died[q] = step
    # larva 0: ages after increment 143, 144 -> class 1 at step 1;  larva 1: 142, 143, 144 -> step 2;  larva 2: step 0
    assert died == {0: 1, 1: 2, 2: 0}, died


def test_lt4_class_by_length_uses_the_length_before_growth():
    """LT4: lethal_class_by "length", bounds [2.5 mm], cold (5, 12), warm (25, 30), D = 0, T = 8, C1 = 10 mm/d so one
    step adds 0.139 mm. The class is evaluated with the length BEFORE GR1 in the step: a larva at 2.49 mm is class 0 in
    step 0 although it ends the step above 2.5 mm, and class 1 (dies) in step 1; a larva at exactly 2.5 mm is class 1
    in step 0."""
    st = _lethal(lethal_class_by="length", lethal_class_bounds=(2.5,), lethal_cold_degc=(5.0, 12.0),
                 lethal_warm_degc=(25.0, 30.0), lethal_exposure_hours=0.0, growth_c1_mm_per_day=10.0)
    j, i, field, lv, run = _rig(3, st, length0=np.array([2.49, 2.5, 1.0]))
    assert list(run.constants.lethal_bounds) == [2.5] and run.constants.lethal_class_mode == 2
    B.set_levels(field, np.arange(3), [8.0] * 3)
    run.step(0)
    assert list(lv.status) == [B.ALIVE, B.DEAD, B.ALIVE]
    assert lv.bsoa.bio_length[0] > 2.5, "the larva ended step 0 above the bound"
    run.step(1)
    assert list(lv.status) == [B.DEAD, B.DEAD, B.ALIVE]
    run.step(2)
    assert lv.status[2] == B.ALIVE and lv.bsoa.bio_length[2] > 1.0     # class 0 for a short larva: T = 8 inside


def test_lt4_class_by_length_an_egg_has_length_zero_not_F():
    """LT4 / GR9 (D-308): an egg's length is 0.0 in the length class, never F: an egg at F = 0.5 with bounds [0.25 mm],
    cold (5, 12), D = 0, T = 8 is in class 0 and lives; a yolk-sac larva of 2.5 mm beside it is in class 1 and dies."""
    st = _lethal(lethal_class_by="length", lethal_class_bounds=(0.25,), lethal_cold_degc=(5.0, 12.0),
                 lethal_warm_degc=(25.0, 30.0), lethal_exposure_hours=0.0)
    j, i, field, lv, run = _rig(2, st, length0=np.array([0.0, 2.5]), stage=np.array([1, 2]))
    lv.bsoa.bio_length[0] = -0.5
    B.set_levels(field, np.arange(2), [8.0] * 2)
    run.step(0)
    assert list(lv.status) == [B.ALIVE, B.DEAD] and lv.bsoa.bio_length[0] < -0.5


def test_lt1_infinite_limits_turn_a_side_off():
    """LT1: cold = -inf and warm = +inf turn a side off; D = 0; T = -40 and T = 80 inside when the limit is off."""
    st = _lethal(lethal_cold_degc=(-B.INF,), lethal_warm_degc=(30.0,), lethal_exposure_hours=0.0)
    j, i, field, lv, run = _rig(3, st)
    B.set_levels(field, np.arange(3), [-40.0, 29.0, 31.0])
    run.step(0)
    assert list(lv.status) == [B.ALIVE, B.ALIVE, B.DEAD]
    st = _lethal(lethal_cold_degc=(0.0,), lethal_warm_degc=(B.INF,), lethal_exposure_hours=0.0)
    j, i, field, lv, run = _rig(3, st)
    B.set_levels(field, np.arange(3), [80.0, 1.0, -1.0])
    run.step(0)
    assert list(lv.status) == [B.ALIVE, B.ALIVE, B.DEAD]
