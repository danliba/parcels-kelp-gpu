"""G6.5 cpu_gpu_bitwise, vertical random walk with constant Kz and with F-KZ files (tolerances.yaml P6.G6.5 cpu_gpu_bitwise;
MERGE_SPEC v1.82 MB3-MB5, v1.89 RW1-RW8, KZ1-KZ9, v1.83 BS13). DRAFT (P6-T2c), not frozen.

CPU twin vs GPU twin of the Visser walk of B (stages 1-3) on identical inputs, 10^5 larvae x 10 steps per case, bitwise (NaN == NaN), count
of mismatching (larva, step, column) == 0. Draws are keyed by (seed, particle_id, step_i, component 16) and are the same on both sides
(counter-based, exact uniforms, no transcendental, RW5); the reflection (fabs, fmod) and the sub-step counts (host arrays) are inputs.
Growth, lethal, migration and beaching are off (neutral settings) so z carries the walk.

TEST INPUTS (recorded): dt 1200 s; 10^5 larvae, 5 % at dry-ring elements, ids a seeded permutation of 0..2*10^5 (not the slot), z in [0, H_e]
with 15 % exactly at 0, H_e or the top of the bottom level; seed 20131001; stage weights .03 / .30 / .30 / .37; constant Kz 0.0 (RW3: z
unchanged), 1.0e-3 and 3.0e4 m^2/s (a reflecting displacement of order 10^4 m per step) with the sub-step arrays of `kz_substeps`
(c_curv 1.0, c_jump 0.5, n_max 64); file mode with the two records of each F-KZ file (constant, linear, curved; variable votkeavt,
records 0 and 1 as idx_a / idx_b, BLEND) through `build_kz_record` (the CPU object goes to both twins, KZ8).
"""
import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import _biolib as BL
import _bglib as G

N = 100_000
STEPS = 10
SEED = 20131001


def _moved(r):
    a, b = r.initial, r.final
    live = (a.bsoa.bio_stage >= 1) & (a.status == G.ALIVE) & (b.status == G.ALIVE)
    return int((live & (b.z != a.z)).sum()), int(live.sum())


@pytest.mark.parametrize("kc", [0.0, 1.0e-3, 3.0e4])
def test_random_walk_constant_kz_bitwise(kc):
    """RW1-RW4, RW6, RW7 with constant Kc (Kc = 0: no draw changes z, RW3; 3e4: reflection at both boundaries, RW6)."""
    assert not G.nan_rule_problems()
    st = BL.settings(seed=SEED, kz_source="constant", kz_constant_m2_per_s=kc)
    pop = G.make_pop(N, SEED + 20, st)
    r = G.twin_run(st, pop, STEPS, nsub=G.constant_nsub(kc, st, G.DT))
    assert r.total == 0, G.result_message(r)
    moved, live = _moved(r)
    if kc > 0:
        assert moved > 0.3 * live, f"only {moved} of {live} larvae moved: the walk is not exercised"
    else:
        assert r.larva_steps > 0.9 * N * STEPS


@pytest.mark.parametrize("name", ["constant", "linear", "curved"])
def test_random_walk_kz_file_bitwise(name):
    """KZ2-KZ6, RW4: Kz from an F-KZ file (cleaned record objects of the CPU build, blended in time by the step scalars, interpolated in the
    vertical at the W points), sub-steps per column from the record; twin vs twin."""
    assert not G.nan_rule_problems()
    st = BL.settings(seed=SEED, kz_source="file", kz_constant_m2_per_s=None, kz_file=str(BL.KZ_DIR / f"kz_{name}.nc"),
                     kz_variable=BL.KZ_VARIABLE)
    constants = bi.biology_constants(st, G.DT)
    kz = G.kz_records(name, st, constants)
    pop = G.make_pop(N, SEED + 21, st)
    r = G.twin_run(st, pop, STEPS, kz=kz)
    assert r.total == 0, G.result_message(r)
    moved, live = _moved(r)
    assert moved > 0.1 * live, f"only {moved} of {live} larvae moved with the {name} Kz file"
