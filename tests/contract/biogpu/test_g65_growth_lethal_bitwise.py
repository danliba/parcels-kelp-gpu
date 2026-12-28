"""G6.5 cpu_gpu_bitwise, growth / stage / lethal / beaching / death record (tolerances.yaml P6.G6.5 cpu_gpu_bitwise; MERGE_SPEC v1.82
MB1-MB5, v1.83 BS6 (3), BS7, BS8, BS9, v1.86 GR1-GR6, v1.87 LT1-LT6). DRAFT (P6-T2c), not frozen.

The CPU twin (`parcels.gpu.bio.interfaces.bio_apply` / `bio_record_exit`) and the GPU twin (`parcels.gpu.cuda.bio.interfaces`, the device
function B in a test kernel) on IDENTICAL inputs, 10^5 larvae x 10 steps per case (the horizon of the entry): every output column (z,
kelp_status, failure_reason, the seven biology columns incl. float32 bio_temperature) bitwise, a pair of NaNs equal (MB3), count of
mismatching (larva, step, column) == 0 (abs 0, rel 0). Each step starts from the CPU outputs of the previous one, so a mismatch is
counted once, where it arises. The end element is computed once (CPU find_elements) and passed to both. The temperature record is a
synthetic float32 field (_bglib.synthetic_tracer), land NaN; F-T's groups are the temperature test's (not here).

TEST INPUTS (recorded; none is a contract number): dt 1200 s; seed 20131001; 10^5 larvae, 5 % at dry-ring elements (no water cell: TS4's
failure state, so no growth and no lethal check), z in [0, H_e] with 15 % exactly at 0, H_e or the top of the bottom level; stages 0
(dead but ALIVE: the BS2 early exit), 1, 2, 3 in proportions .03 / .30 / .30 / .37; lengths within 5e-4 mm of a threshold for a third
of them; eggs hold minus F in the length column (GR9); egg duration D-308's values; growth C1 0.1 mm/d, C2 0.02 mm/(d degC),
T_thres 10 degC, hatch 2.5 mm, feeding 4.5 mm (the egg case: G1 / G2, 2.2 / 3.2 mm; changed 2026-12-28, P6-T2t); lethal age classes by
2 and 4 days (cold 12 / 10 / 8, warm 26 / 28 / 30 degC), length classes by 2 and 4 mm, exposure D = 1 h (3 steps).

"State after a death" (D-296 M1; BS6 (4) and its test idea, BS5; added by P6-T2k): one run per build (a child process each; this file
is the child script) on the KELP path: the W10 10k set, biology on with cold limit 60 degC (above every water T), warm +inf,
exposure 0 h, so that every evaluated larva dies in step 1; 4 steps of 1200 s, one execute per step, then a checkpoint.
"""
import json
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":                                  # the child run of "State after a death": pytest's conftest paths
    _here = Path(__file__).resolve().parent
    for _p in (_here.parent / "runloop", _here.parent / "bio", _here.parent, _here):
        sys.path.insert(0, str(_p))

import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import _biolib as BL
import _bglib as G

N = 100_000
STEPS = 10
SEED = 20131001


def _guard():
    assert not G.nan_rule_problems(), G.nan_rule_problems()
    assert G.tol("cpu_gpu_bitwise")["abs"] == 0 and G.tol("cpu_gpu_bitwise")["rel"] == 0


def _run(st, seed, **kw):
    constants = bi.biology_constants(st, G.DT)
    pop = G.make_pop(N, seed, st, d_steps=constants.d_steps, **kw)
    return G.twin_run(st, pop, STEPS)


def test_growth_and_stage_bitwise():
    """GR1-GR5: growth with C1, C2, T_thres from the synthetic T, stage transitions at the length thresholds, bio_temperature
    float32(T) stored; no-water larvae keep the float32 constant 0x7FC00000 and do not grow."""
    _guard()
    st = BL.settings(seed=SEED)
    r = _run(st, SEED)
    assert r.total == 0, G.result_message(r)
    assert r.larva_steps >= 0.9 * N * STEPS and r.n_no_water > 0
    assert r.ts4_bad == 0, f"{r.ts4_bad} no-water larvae without the exact float32 NaN constant 0x7FC00000 on the GPU"
    a, b = r.initial.bsoa, r.final.bsoa
    grew = int((b.bio_length > a.bio_length).sum())
    staged = int((b.bio_stage != a.bio_stage).sum())
    assert grew > 0.3 * N, f"only {grew} larvae grew: the test does not exercise growth"
    assert staged > 100, f"only {staged} stage changes: the thresholds are not exercised"


@pytest.mark.parametrize("growth", [(-0.598, 0.046), (0.23, 0.0)], ids=["G1", "G2"])
def test_eggs_through_hatching_bitwise(growth):
    """GR7-GR9, MB4: eggs develop with the shared bio_exp on the trilinear T, hatch at F >= 1 and grow from that step, CPU vs
    GPU bitwise (every column, F included), with G1 and G2 among the inputs, lethal limits 12 / 24 degC (1 h). FAILS if no egg
    hatches, none stays an egg with a larger F, none dies, or no egg lacks a temperature."""
    _guard()
    st = BL.settings(seed=SEED, length_hatch_mm=2.2, length_feeding_mm=3.2, growth_c1_mm_per_day=growth[0],
                     growth_c2_mm_per_day_per_degc=growth[1], growth_t_thres_degc=13.0, lethal_cold_degc=(12.0,),
                     lethal_warm_degc=(24.0,), lethal_exposure_hours=1.0)
    r = _run(st, SEED + 6, stage_weights=(0.02, 0.78, 0.10, 0.10))
    assert r.total == 0, G.result_message(r)
    assert r.ts4_bad == 0
    a, b = r.initial.bsoa, r.final.bsoa
    egg = a.bio_stage == 1
    hatched = egg & (b.bio_stage >= 2)
    developing = egg & (b.bio_stage == 1) & (b.bio_length < a.bio_length)
    died = egg & (b.bio_stage == 0)
    unchanged = egg & (b.bio_stage == 1) & (b.bio_length == a.bio_length)
    counts = (int(hatched.sum()), int(developing.sum()), int(died.sum()), int(unchanged.sum()))
    assert counts[0] > 1000 and counts[1] > 1000 and counts[2] > 100 and counts[3] > 100, f"vacuous: {counts}"
    assert (np.abs(b.bio_length[hatched] - 2.2) < 0.2).all(), "a newly hatched larva is not near 2.2 mm"
    assert ((b.bio_length[developing] <= 0.0) & (b.bio_length[developing] > -1.0)).all()


def test_lethal_age_classes_bitwise():
    """LT1-LT5 by age classes (bounds 2 and 4 days), cold / warm limits per class, exposure counter bio_out_steps and the death
    (bio_stage 0, bio_cause 1, kelp_status DEAD) bitwise."""
    _guard()
    st = BL.settings(seed=SEED, lethal_class_by="age", lethal_class_bounds=(2.0, 4.0), lethal_cold_degc=(12.0, 10.0, 8.0),
                     lethal_warm_degc=(26.0, 28.0, 30.0), lethal_exposure_hours=1.0)
    r = _run(st, SEED + 1)
    assert r.total == 0, G.result_message(r)
    died = int(((r.final.bsoa.bio_cause == 1) & (r.initial.bsoa.bio_cause == 0)).sum())
    assert died > 100, f"only {died} lethal deaths: the lethal branch is not exercised"
    assert int((r.final.bsoa.bio_out_steps > 0).sum()) > 100


def test_lethal_length_classes_bitwise():
    """LT1-LT5 by length classes (bounds 2 and 4 mm; the class follows the length that grows in the same run)."""
    _guard()
    st = BL.settings(seed=SEED, lethal_class_by="length", lethal_class_bounds=(2.0, 4.0), lethal_cold_degc=(12.0, 10.0, 8.0),
                     lethal_warm_degc=(26.0, 28.0, 30.0), lethal_exposure_hours=1.0)
    r = _run(st, SEED + 2)
    assert r.total == 0, G.result_message(r)
    died = int(((r.final.bsoa.bio_cause == 1) & (r.initial.bsoa.bio_cause == 0)).sum())
    assert died > 100, f"only {died} lethal deaths"


def test_beaching_bitwise():
    """BS9: beaching on, 5 % of the larvae at dry-ring elements: death record (bio_stage 0, bio_cause 2, kelp_status / failure_reason as
    B returns them) and the early exit of the dead, bitwise; the others unchanged by the rule."""
    _guard()
    st = BL.settings(seed=SEED, beaching=True)
    r = _run(st, SEED + 3, ring_fraction=0.05)
    assert r.total == 0, G.result_message(r)
    beached = int(((r.final.bsoa.bio_cause == 2) & (r.initial.bsoa.bio_cause == 0)).sum())
    assert beached > 0.03 * N, f"only {beached} beached larvae of about {0.05 * N:.0f} at ring elements"
    assert r.ts4_bad == 0


def test_death_record_bitwise():
    """BS6 (3): bio_record_exit of the CPU and GPU twins on 10^5 slots with every (status_before, status_after, stage) combination:
    bio_stage = 0 and bio_cause = 3 exactly where before is ALIVE, after is OUTSIDE and 1 <= stage <= 3; nothing else changes. Twin vs twin
    bitwise, and both against an independent NumPy statement of the rule."""
    import parcels.gpu.cuda.bio.interfaces as gbi
    _guard()
    rng = np.random.default_rng(SEED + 4)
    n = N
    before = rng.choice(np.array([G.ALIVE, G.BEACHED, G.OUTSIDE, G.NOT_RELEASED, G.DEAD], np.int8), n)
    after = rng.choice(np.array([G.ALIVE, G.BEACHED, G.OUTSIDE, G.NOT_RELEASED, G.DEAD], np.int8), n)
    stage = rng.integers(0, 5, n).astype(np.int8)
    st = BL.settings(seed=SEED)
    pop = G.make_pop(n, SEED + 4, st)
    pop.bsoa.bio_stage[:] = stage
    pop.bsoa.bio_cause[:] = rng.integers(0, 3, n).astype(np.int8)
    slots = rng.permutation(n).astype(np.int64)
    ref = pop.copy()
    row = slots                                            # before / after are aligned with `slots`: entry m is slot slots[m]
    kill = (before == G.ALIVE) & (after == G.OUTSIDE) & (stage[row] >= 1) & (stage[row] <= 3)
    ref.bsoa.bio_stage[row[kill]] = 0
    ref.bsoa.bio_cause[row[kill]] = 3
    outs = []
    for twin in (bi, gbi):
        p = pop.copy()
        twin.bio_record_exit(p.bsoa, slots, before, after)
        outs.append(p)
    assert kill.sum() > 1000, "the rule is not exercised"
    for c in G.BIO_COLUMNS:
        assert G.n_mismatch(getattr(outs[0].bsoa, c), getattr(outs[1].bsoa, c)) == 0, f"{c}: CPU twin vs GPU twin"
        assert G.n_mismatch(getattr(outs[0].bsoa, c), getattr(ref.bsoa, c)) == 0, f"{c}: CPU twin vs the rule of BS6 (3)"


def test_combined_all_processes_bitwise():
    """All processes on together (BS8's order: age, beaching, T, lethal, growth, migration, random walk; clock day / night, constant Kz
    1e-3 m^2/s with the host sub-step counts, age-class migration, length-class lethal, beaching): CPU twin vs GPU twin."""
    _guard()
    st = BL.settings(seed=SEED, beaching=True, lethal_class_by="length", lethal_class_bounds=(2.0, 4.0),
                     lethal_cold_degc=(12.0, 10.0, 8.0), lethal_warm_degc=(26.0, 28.0, 30.0), lethal_exposure_hours=1.0,
                     migration_depth_by="age", migration_age_bounds_days=(3.0, 6.0), day_depth_m=(5.0, 15.0, 25.0),
                     night_depth_m=(20.0, 35.0, 50.0), vmax_m_per_s=0.002, kz_source="constant", kz_constant_m2_per_s=1.0e-3,
                     daynight_mode="clock")
    constants = bi.biology_constants(st, G.DT)
    pop = G.make_pop(N, SEED + 5, st, d_steps=constants.d_steps)
    r = G.twin_run(st, pop, STEPS, nsub=G.constant_nsub(1.0e-3, st, G.DT))
    assert r.total == 0, G.result_message(r)
    assert r.ts4_bad == 0


# ------------------------------------------------------------------------- "State after a death" (D-296 M1; BS6 (4) test idea, BS5)
DEATH_STEPS = 4                                            # step 1 kills; steps 2..4 are the "later steps"
DEATH_COLD_DEGC = 60.0                                     # above every water T of the records
FROZEN_AFTER_DEATH = ("soa__lon", "soa__lat", "soa__z", "soa__kelp_status", "soa__failure_reason",
                      *(f"bio__{c}" for c in G.BIO_COLUMNS))


def _death_child(device: str, out: Path) -> None:
    """One build's run (child process): a dump after each step and a checkpoint after the last. Asserts only the import origin."""
    import os

    import _rl
    import p2lib
    import parcels
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri

    assert os.path.realpath(parcels.__file__).startswith(str(G.REPO.resolve()) + "/src/"), parcels.__file__
    os.environ.pop("PARCELS_KELP_CAPACITY", None)
    os.environ["PARCELS_KELP_DEVICE"] = device
    cfg = BL.write_run_config(out / "run.toml", biology=BL.bio_table(
        lethal_cold_degc=DEATH_COLD_DEGC, lethal_warm_degc=BL.INF, lethal_exposure_hours=0.0))
    rel = p2lib.release_set()
    pset = parcels.ParticleSet(fieldset=p2lib.make_fieldset(), x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy())
    with p2lib.kelp_env(config=cfg):
        for k in range(1, DEATH_STEPS + 1):
            _rl.run_steps(pset, [ri.AdvectionRK4_3D_KELP], 1)
            dump = _rl.state_dump(pset)
            state = bi.kelp_biology_state(pset)
            for c in G.BIO_COLUMNS:
                dump[f"bio__{c}"] = np.array(getattr(state, c))
            np.savez(str(out / f"step{k}.npz"), **dump)
        kio.write_checkpoint(pset, out / "ck.npz", overwrite=True)


def _by_id(d: dict) -> dict:
    """The occupied slots of a dump or checkpoint, every soa__ / bio__ member ordered by particle_id."""
    occ = G.occupied(d)
    order = occ[np.argsort(d["soa__particle_id"][occ], kind="stable")]
    return {k: v[order] for k, v in d.items() if k.startswith(("soa__", "bio__"))}


def test_state_after_a_death_is_zero_on_both_builds_and_the_dead_stay_frozen(tmp_path, record_property):
    """BS6 (4) / BS5 (D-296 M1): at the end of the death step and of each later step, and in `soa__state` of a checkpoint written after
    them, `state` per particle_id is equal CPU vs GPU and is 0 for every DEAD larva (integers, exact); the biology columns, codes and
    positions of the dead larvae are bitwise unchanged on each build over the later steps. FAILS if no larva is DEAD."""
    import p2lib
    runs = {}
    for device in ("cpu", "cuda"):
        out = tmp_path / device
        out.mkdir()
        p = subprocess.run([str(G.REPO / "orchestra" / "bin" / "run"), "python", str(Path(__file__).resolve()), device, str(out)],
                           cwd=str(G.REPO), env=G.child_env(), capture_output=True, text=True, timeout=1800)
        assert p.returncode == 0, f"{device}: {G.child_tail(p)}"
        runs[device] = {k: _by_id(G.load_npz(out / f"step{k}.npz")) for k in range(1, DEATH_STEPS + 1)}
        runs[device]["ck"] = _by_id(G.load_npz(out / "ck.npz"))
    n = len(p2lib.release_set())
    n_dead = {dev: int((runs[dev][1]["soa__kelp_status"] == G.DEAD).sum()) for dev in runs}
    record_property("n_dead_after_step_1", json.dumps(n_dead))
    print(f"[G6.5 state after a death] DEAD after step 1: {n_dead} of {n}")
    assert min(n_dead.values()) > 0, f"no larva is DEAD: {n_dead}"
    problems = []
    for at in (*range(1, DEATH_STEPS + 1), "ck"):
        where = "checkpoint" if at == "ck" else f"step {at}"
        c, g = runs["cpu"][at], runs["cuda"][at]
        assert np.array_equal(c["soa__particle_id"], np.arange(n)) and np.array_equal(g["soa__particle_id"], np.arange(n)), where
        dead_c, dead_g = c["soa__kelp_status"] == G.DEAD, g["soa__kelp_status"] == G.DEAD
        if not np.array_equal(dead_c, dead_g):
            problems.append(f"{where}: the DEAD sets differ ({int(dead_c.sum())} CPU, {int(dead_g.sum())} GPU)")
        n_diff = int((c["soa__state"] != g["soa__state"]).sum())
        if n_diff:
            problems.append(f"{where}: state differs CPU vs GPU for {n_diff} particle_ids")
        for dev, d, dead in (("cpu", c, dead_c), ("cuda", g, dead_g)):
            if int(dead.sum()) != n_dead[dev]:
                problems.append(f"{where} {dev}: {int(dead.sum())} DEAD, {n_dead[dev]} after step 1")
            bad = d["soa__state"][dead] != 0
            if bad.any():
                problems.append(f"{where} {dev}: state != 0 for {int(bad.sum())} DEAD larvae, values "
                                f"{sorted(set(d['soa__state'][dead][bad].tolist()))}")
            if at not in (1, "ck"):
                first = runs[dev][1]
                dead1 = first["soa__kelp_status"] == G.DEAD
                for col in FROZEN_AFTER_DEATH:
                    k = G.n_bits(d[col][dead1], first[col][dead1])
                    if k:
                        problems.append(f"{where} {dev}: {col} of {k} dead larvae changed since step 1")
    assert not problems, problems


if __name__ == "__main__":
    _death_child(sys.argv[1], Path(sys.argv[2]))
