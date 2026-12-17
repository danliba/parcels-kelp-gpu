"""G6.4 Visser's well-mixed test (tolerances.yaml P6.G6.4 rw_well_mixed, rw_well_mixed_detects_naive; MERGE_SPEC v1.89 RW1-RW7,
KZ3-KZ6, v1.93 VG4). DRAFT (P6-T2a2), not frozen.

100,000 larvae spread uniformly on [0, H] in one column at t = 0, 2 simulated days (144 steps of 1200 s), horizontal motion
off (function level, `bio_apply`), Kz from the F-KZ files (constant, linear, curved; each with fill at land and below the
floor and negative values: the cleaning of KZ3 is in the path) on the deep, shelf and partial-bottom columns; 20 equal
depth bins; the metric is max over bins and the output days (day 1 = step 72, day 2 = step 144) of abs(n_b - N/20) /
(N/20), required <= rel 0.07 (tolerances.yaml, approved D-270 F4, set before data; about 5 sigma of the binomial
noise). The test of the test runs the NAIVE scheme (the K' terms removed) on the linear profile with the same inputs
through an independent NumPy reference (_biolib.walk_step(drift=False)) fed with the implementation's own cleaned record
and sub-step counts: its deviation must EXCEED 0.07 (and, by the F-KZ design rule, reach 3 x 0.07 on day 2 at the shelf
column).

TEST INPUTS (recorded): N = 100000, 20 bins, 144 steps, dt 1200 s, seed 20131001, ids 0..N-1, T 15 degC, stage 1 eggs
(growth off); sub-step settings c_curv 0.025, c_jump 0.5, kz_substep_max 256. FINDING (reported to the conductor): at
c_curv 0.5 / c_jump 0.5 (n about 10) a NumPy reference of this contract's scheme leaves the strongly curved profile
at the shelf column with a deviation of about 0.6 (n 40: 0.24; n 160: 0.07), because K is piecewise linear with a
piecewise-constant K' (KZ5): that is the "contract issue" case of KZ5's note on OPEN-P6-12; the test uses the n a correct
implementation needs (c_curv 0.025 gives n about 200 on this profile).
"""
from __future__ import annotations

import numpy as np
import pytest

import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as B

DT = 1200.0
N = 100_000
NBINS = 20
NSTEPS = 144
OUTPUT_STEPS = (72, 144)
C_CURV, C_JUMP, N_MAX = 0.025, 0.5, 256
NAMES = ("constant", "linear", "curved")


def _st(name):
    return B.settings(kz_source="file", kz_constant_m2_per_s=None, kz_file=str(B.KZ_DIR / f"kz_{name}.nc"),
                      kz_variable=B.KZ_VARIABLE, kz_substep_c_curv=C_CURV, kz_substep_c_jump=C_JUMP,
                      kz_substep_max=N_MAX, growth_c1_mm_per_day=0.0, growth_c2_mm_per_day_per_degc=0.0,
                      length_init_mm=1.0, length_hatch_mm=2.0, length_feeding_mm=3.0)


def _deviation(z, H):
    counts = np.histogram(z, bins=NBINS, range=(0.0, H))[0]
    return np.abs(counts - N / NBINS) / (N / NBINS), counts


def _need():
    p2lib.need(*[B.KZ_DIR / f"kz_{n}.nc" for n in NAMES], *[B.KZ_DIR / f"kz_expected_{n}.npy" for n in NAMES],
               what="F-KZ fixture")


def _chi2_p(counts):
    try:
        from scipy import stats
    except ImportError:                                           # reported value only
        return None
    return float(stats.chisquare(counts).pvalue)


@pytest.mark.parametrize("name", NAMES)
def test_visser_well_mixed_uniform_stays_uniform(name, record_property):
    """P6.G6.4 rw_well_mixed (rel 0.07): uniform in, uniform out, on the deep, shelf and partial-bottom columns, with the F-KZ
    file `name` (fill and negative values cleaned by KZ3); max relative bin deviation at day 1 and day 2 <= 0.07; the
    chi-square p-value is reported."""
    tol = B.tolerance("rw_well_mixed")
    assert float(tol["rel"]) == 0.07 and float(tol["abs"]) == 0.0
    _need()
    m = B.mesh()
    st = _st(name)
    c = bi.biology_constants(st, DT)
    recs = [bi.build_kz_record(B.KZ_DIR / f"kz_{name}.nc", B.KZ_VARIABLE, r, m, c, st) for r in (0, 1)]
    rng = np.random.default_rng(6214)
    worst_all = 0.0
    for cname in ("deep", "shelf", "partial"):
        j, i = B.columns()[cname]
        H = float(B.column_depth(j, i))
        z0 = rng.uniform(0.0, H, N)
        lv = B.Larvae.in_column(j, i, z0, B.make_bsoa(N, stage=1))
        field = B.empty_temp_field()
        B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
        run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, field), kz=(recs[0], recs[0]))
        record_property(f"{name}_{cname}_nsub", int(recs[0].kz_nsub[j, i]))
        worst = 0.0
        for step in range(NSTEPS):
            run.step(step)
            if step + 1 in OUTPUT_STEPS:
                dev, counts = _deviation(lv.z, H)
                worst = max(worst, float(dev.max()))
                record_property(f"{name}_{cname}_day{(step + 1) // 72}_maxdev", float(dev.max()))
                record_property(f"{name}_{cname}_day{(step + 1) // 72}_chi2_p", _chi2_p(counts))
        assert (lv.z >= 0.0).all() and (lv.z <= H).all() and (lv.status == B.ALIVE).all()
        assert worst <= float(tol["rel"]), f"{name} / {cname}: max relative bin deviation {worst:.4f} > {tol['rel']}"
        worst_all = max(worst_all, worst)
    record_property(f"{name}_worst", worst_all)


def test_naive_scheme_without_the_kprime_terms_is_detected(record_property):
    """P6.G6.4 rw_well_mixed_detects_naive (rel 0.07, test of the test): the same run on the linear profile with the
    K' terms removed (naive Visser: z_new = fold(z + R sqrt(6 K(z) dt_s)), no drift, K evaluated at z) departs from uniform:
    max relative bin deviation EXCEEDS 0.07 at the shelf column, and reaches 3 x 0.07 at day 2 (F-KZ design rule); the
    well-mixed metric of this file is the one applied. Profile and sub-step counts are the implementation's own
    (build_kz_record); the naive walk is the NumPy reference."""
    tol = float(B.tolerance("rw_well_mixed_detects_naive")["rel"])
    assert tol == 0.07
    _need()
    m = B.mesh()
    st = _st("linear")
    c = bi.biology_constants(st, DT)
    rec = bi.build_kz_record(B.KZ_DIR / "kz_linear.nc", B.KZ_VARIABLE, 0, m, c, st)
    j, i = B.columns()["shelf"]
    ka = np.asarray(rec.kz, np.float32)
    prof = B.Profile(j, i, ka)
    H, n_sub = prof.H, int(rec.kz_nsub[j, i])
    rng = np.random.default_rng(6215)
    z = rng.uniform(0.0, H, N)
    pid = np.arange(N, dtype=np.int64)
    devs = []
    for step in range(NSTEPS):
        z = B.walk_step(z, pid, st.seed, step, H, DT, n_sub, "shortcut", profile=prof, drift=False)
        if step + 1 in OUTPUT_STEPS:
            devs.append(float(_deviation(z, H)[0].max()))
    record_property("naive_maxdev_day1_day2", devs)
    record_property("naive_n_sub", n_sub)
    assert max(devs) > tol, f"the naive scheme must fail the well-mixed test, deviations {devs}"
    assert devs[-1] >= 3.0 * tol, f"design rule: naive departure at day 2 must be >= 3 x {tol}, got {devs[-1]:.3f}"
