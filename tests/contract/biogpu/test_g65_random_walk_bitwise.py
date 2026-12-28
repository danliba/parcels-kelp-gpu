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


# ---------------------------------------------------------------------------------------------- TS4 (b) (added P6-T2v)
def _beside_land(st) -> tuple:
    """Living larvae (stages 1-3) of a water element whose trilinear temperature is NaN at step 0 (TS4 (b): a land T point
    is in the stencil). Returns (Pop, coast, land_in_stencil): coast = one of the four T columns has no water (TS4's *coast*,
    else *sea floor*); land_in_stencil = one of TS2's eight T cells has k >= nlev."""
    pop = G.make_pop(N, SEED + 22, st, ring_fraction=0.0, stage_weights=(0.0, 1.0, 1.0, 1.0))
    sm, nlev = BL.smesh(), np.asarray(BL.mesh().nlev)
    T = bi.sample_temperature(sm, G.synthetic_tracer(0, 0.0), G.synthetic_tracer(1, 2.0), G.scalars_for(0, G.DT), pop.lon,
                              pop.lat, pop.z, elem_end=pop.elem)
    ej = np.asarray(sm.elem_ji)[np.maximum(pop.elem, 0)]
    water = (pop.elem >= 0) & (nlev[ej[:, 0], ej[:, 1]] >= 1)
    sel = np.nonzero(water & np.isnan(np.asarray(T)))[0]
    coast, land = np.zeros(len(sel), bool), np.zeros(len(sel), bool)
    for m, r in enumerate(sel.tolist()):
        k0, j0, i0 = BL.tri_stencil(float(pop.lon[r]), float(pop.lat[r]), float(pop.z[r]), int(ej[r, 0]), int(ej[r, 1]))[:3]
        columns = nlev[j0:j0 + 2, i0:i0 + 2]
        coast[m] = bool((columns == 0).any())
        land[m] = bool((columns <= k0 + 1).any())
    bsoa = bi.BiologySoA(**{c: np.array(getattr(pop.bsoa, c))[sel] for c in G.BIO_COLUMNS})
    sub = G.Pop(pop.lon[sel], pop.lat[sel], pop.z[sel], pop.status[sel], pop.reason[sel], pop.pid[sel], pop.elem[sel], bsoa)
    return sub, coast, land


def test_random_walk_kz_file_larva_beside_land_without_temperature_mixes_bitwise():
    """TS4 (b) with BS8 (8), RW7, KZ4: in a water column a larva whose T is NaN because a land T point is in its stencil gets
    no development, no growth and no lethal check, but the walk with a Kz file acts on it as on any larva. CPU twin and GPU
    twin bitwise. One step: every such larva moves (F-KZ constant file, K > 0 in water); 10 steps: bitwise only more steps.
    Fails if such larvae are skipped by the walk (their z stays)."""
    assert not G.nan_rule_problems()
    name = "constant"
    st = BL.settings(seed=SEED, kz_source="file", kz_constant_m2_per_s=None, kz_file=str(BL.KZ_DIR / f"kz_{name}.nc"),
                     kz_variable=BL.KZ_VARIABLE)
    constants = bi.biology_constants(st, G.DT)
    kz = G.kz_records(name, st, constants)
    pop, coast, land = _beside_land(st)
    assert land.all(), f"{int((~land).sum())} selected larvae have no land T point in their stencil"
    assert coast.sum() >= 100 and (~coast).sum() >= 100, f"coast {int(coast.sum())}, sea floor {int((~coast).sum())}"

    one = G.twin_run(st, pop, 1, kz=kz)
    assert one.total == 0, G.result_message(one)
    still = (one.final.z == one.initial.z)
    assert not still.any(), (f"{int(still.sum())} of {pop.n} larvae without a temperature did not move (coast "
                             f"{int(still[coast].sum())} of {int(coast.sum())}, sea floor {int(still[~coast].sum())})")
    assert (one.gpu_bits_final["z"] != one.initial.z).all(), "the GPU twin left a larva without a temperature where it was"
    temp = np.asarray(one.final.bsoa.bio_temperature, np.float32).view(np.uint32)
    assert (temp == 0x7FC00000).all(), "not every selected larva is in TS4's failure state"
    for c in ("bio_stage", "bio_length"):
        assert G.n_bits(getattr(one.final.bsoa, c), getattr(one.initial.bsoa, c)) == 0, f"{c} changed without a temperature"

    r = G.twin_run(st, pop, STEPS, kz=kz)
    assert r.total == 0, G.result_message(r)
