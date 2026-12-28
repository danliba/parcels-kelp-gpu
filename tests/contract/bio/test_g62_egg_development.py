"""G6.2 egg_development (tolerances.yaml P6.G6.2: abs 0, rel 0; MERGE_SPEC v2.02 GR7-GR9, MB4, BS8, BS9; D-308). P6-T2t.

Subject: the CPU twin `bio_apply`. Reference: a Python float recursion written from the contract (_biolib.egg_recursion,
bio_exp_ref) and the human's nine values of D-308. Nothing is read from the implementation.

TEST INPUTS: D-308's egg values (a 4.1544, b 0.038, c 0.0715, d 1.6558, i 11), length_hatch 2.2 mm, feeding 3.2 mm, the two
growth settings G1 and G2, lethal limits 12 / 24 degC with 24 h; steps of 1200 s. Temperatures are set by filling WHOLE
levels of the record, and each larva sits exactly on a T point of its level (all TS2 weights 0), so its T is the level's
value bit for bit whatever the stencil reads with weight 0.
"""
from __future__ import annotations

import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import p2lib
import _biolib as B

DT = 1200.0
TEMPS = (12.0, 14.0, 15.0, 16.0, 17.0, 18.0, 20.0, 22.0, 24.0)
D_HUMAN = (63.6, 58.9, 56.7, 54.6, 52.6, 50.6, 46.9, 43.5, 40.3)            # h, D-308
G1 = dict(growth_c1_mm_per_day=-0.598, growth_c2_mm_per_day_per_degc=0.046, growth_t_thres_degc=13.0)
G2 = dict(growth_c1_mm_per_day=0.23, growth_c2_mm_per_day_per_degc=0.0, growth_t_thres_degc=13.0)
AFTER = 10                                                                    # steps followed after hatching


def _settings(growth, **over):
    d = dict(length_hatch_mm=2.2, length_feeding_mm=3.2)
    d.update(growth)
    d.update(over)
    return B.settings(**d)


def _field(levels: dict, other: float = 16.0) -> np.ndarray:
    """Whole levels filled: level k holds levels[k] (else `other`) at every water cell, NaN at land."""
    land = B.land_mask()
    f = np.full(land.shape, np.float32(other))
    for k, v in levels.items():
        f[k] = np.float32(v)
    f[land] = np.nan
    return f


def _on_t_points(n_levels, st, stage=1, column=0.0):
    """n_levels larvae, larva m on the T point (level m) of the deep column (all neighbours wet)."""
    j, i = B.columns()["deep"]
    X, Y, Z = B.t_axes()
    assert int(B.mesh().nlev[j, i]) > n_levels + 1
    bsoa = B.make_bsoa(n_levels, stage=stage, length=column)
    lv = B.Larvae(np.full(n_levels, X[i]), np.full(n_levels, Y[j]), np.array(Z[:n_levels]), bsoa)
    return lv


def _step(run, field):
    run.tracer = bi.RecordTracer(0, field)
    run.step()


def _state(lv):
    b = lv.bsoa
    return (b.bio_length.copy(), b.bio_stage.copy(), b.bio_stage_steps.copy(), b.bio_out_steps.copy(), b.bio_cause.copy())


def _bits(x) -> int:
    return int(np.float64(x).view(np.uint64))


def _check(history, refs, names=("column", "stage", "stage_steps", "out_steps", "cause")):
    """Compare the per-step states of all larvae with their recursions; returns the list of the first mismatches."""
    bad = []
    for n, state in enumerate(history):
        for p, ref in enumerate(refs):
            got = tuple(a[p] for a in state)
            want = ref[n]
            for name, g, w in zip(names, got, want):
                same = _bits(g) == _bits(w) if name == "column" else int(g) == int(w)
                if not same:
                    bad.append((n + 1, p, name, g.item(), w))
    return bad[:8]


def test_gr7_constants_and_duration_at_nine_temperatures(record_property):
    """GR7 / MB4: the host constants egg_b, egg_f0; one step of nine eggs from F = 0 gives -column == dF == f0 * bio_exp(b T)
    bitwise, and D(T) = dt_h / dF rounds to the human's nine values at 0.1 h."""
    st = _settings(G1)
    c = bi.biology_constants(st, DT)
    b, f0 = B.egg_host(st, DT)
    assert _bits(c.egg_b) == _bits(b) and _bits(c.egg_f0) == _bits(f0), (c.egg_b, c.egg_f0, b, f0)
    lv = _on_t_points(len(TEMPS), st)
    run = B.Run(st, DT, lv)
    _step(run, _field(dict(enumerate(TEMPS))))
    dF = -lv.bsoa.bio_length
    want = np.array([f0 * B.bio_exp_ref(b * T) for T in TEMPS])
    assert B.same_bits(dF, want), list(zip(TEMPS, dF, want))
    D = (DT / 3600.0) / dF
    record_property("D_hours", [round(float(v), 4) for v in D])
    assert [round(float(v), 1) for v in D] == list(D_HUMAN), list(zip(TEMPS, D))
    assert (lv.bsoa.bio_stage == 1).all()


@pytest.mark.parametrize("growth", [G1, G2], ids=["G1", "G2"])
def test_gr8_hatching_at_constant_temperature(growth, record_property):
    """GR8: at constant T each egg hatches at step n with 0 <= n dt - D(T) < dt; column, stage, stage steps, counter and cause
    equal the recursion bitwise at every step up to 10 steps after the last hatch; in the hatching step L = 2.2 mm plus that
    step's full growth; the age at hatching is bio_age_steps - bio_stage_steps."""
    st = _settings(growth, lethal_cold_degc=(12.0,), lethal_warm_degc=(24.0,), lethal_exposure_hours=24.0)
    n_t = len(TEMPS)
    lv = _on_t_points(n_t, st)
    run = B.Run(st, DT, lv)
    field = _field(dict(enumerate(TEMPS)))
    steps = int(max(B.egg_duration_h(T) for T in TEMPS) * 3600.0 / DT) + 2 + AFTER
    history, hatch = [], [None] * n_t
    for n in range(1, steps + 1):
        _step(run, field)
        history.append(_state(lv))
        for p in range(n_t):
            if hatch[p] is None and lv.bsoa.bio_stage[p] >= 2:
                hatch[p] = (n, float(lv.bsoa.bio_length[p]))
                assert int(lv.bsoa.bio_age_steps[p]) == n and int(lv.bsoa.bio_stage_steps[p]) == 0
    assert all(h is not None for h in hatch), hatch
    hours = {T: hatch[p][0] * DT / 3600.0 for p, T in enumerate(TEMPS)}
    line = ", ".join(f"T={T:g}: hatch at {hours[T]:.3f} h (D={B.egg_duration_h(T):.3f} h)" for T in (15.0, 16.0, 17.0))
    print(f"[G6.2 egg_development] {line}")
    record_property("hatch_hours_15_16_17", line)
    for p, T in enumerate(TEMPS):
        n = hatch[p][0]
        lag = n * DT - B.egg_duration_h(T) * 3600.0
        assert 0.0 <= lag < DT, (T, n, lag)
        rate = st.growth_c1_mm_per_day + st.growth_c2_mm_per_day_per_degc * max(T, st.growth_t_thres_degc)
        assert _bits(hatch[p][1]) == _bits(st.length_hatch_mm + rate * (DT / 86400.0)), (T, hatch[p][1])
    age_at_hatch = lv.bsoa.bio_age_steps - lv.bsoa.bio_stage_steps
    assert list(age_at_hatch) == [h[0] for h in hatch]
    refs = [list(B.egg_recursion([T] * steps, st, DT)) for T in TEMPS]
    assert not _check(history, refs), _check(history, refs)


def test_gr8_F_and_the_lethal_counter_are_independent():
    """GR8 / LT2: a T series that leaves the lethal range (40 steps at 10 degC, later 40 at 25 degC) and returns resets the
    counter and leaves F's recursion (which keeps developing at the outside temperatures) unchanged; an egg held at 10 degC
    dies at step 72 with cause 1 and keeps the column -F it had. The same series with the lethal limits off gives the same F."""
    series = [16.0] * 30 + [10.0] * 40 + [16.0] * 5 + [25.0] * 40 + [16.0] * 70
    cold = [10.0] * len(series)
    on = dict(lethal_cold_degc=(12.0,), lethal_warm_degc=(24.0,), lethal_exposure_hours=24.0)
    st = _settings(G1, **on)
    lv = _on_t_points(2, st)
    run = B.Run(st, DT, lv)
    lv_off = _on_t_points(2, st)
    run_off = B.Run(_settings(G1), DT, lv_off)
    history, off = [], []
    for T in series:
        field = _field({0: T, 1: 10.0})
        _step(run, field)
        _step(run_off, field)
        history.append(_state(lv))
        off.append(_state(lv_off))
    refs = [list(B.egg_recursion(s, st, DT)) for s in (series, cold)]
    assert not _check(history, refs), _check(history, refs)
    out = [int(h[3][0]) for h in history]
    assert max(out) == 40 and out[70] == 0 and history[-1][1][0] == 2, "the series did not exercise reset and hatching"
    assert history[-1][1][1] == 0 and history[-1][4][1] == 1 and -1.0 < history[-1][0][1] < 0.0
    assert _bits(history[-1][0][1]) == _bits(history[71][0][1]), "F of the dead egg changed"
    for n in range(len(series)):
        assert _bits(history[n][0][0]) == _bits(off[n][0][0]), f"step {n + 1}: the lethal setting changed F"


def test_gr8_resume_in_mid_egg_stage_from_the_columns_alone():
    """GR9: the biology columns are the whole state: a new set built from a copy of the columns at step 80 (mid egg stage)
    continues bitwise as the unbroken run and hatches at the same step."""
    st = _settings(G2)
    field = _field(dict(enumerate(TEMPS)))
    n_t, steps, half = len(TEMPS), 200, 80
    lv = _on_t_points(n_t, st)
    run = B.Run(st, DT, lv)
    lv2 = run2 = None
    for n in range(1, steps + 1):
        _step(run, field)
        if n > half:
            _step(run2, field)
            for a, b in zip(_state(lv), _state(lv2)):
                assert B.same_bits(a, b), f"step {n}"
        if n == half:
            assert (lv.bsoa.bio_stage == 1).all() and (lv.bsoa.bio_length < 0.0).all()
            copy = bi.BiologySoA(**{c: np.array(getattr(lv.bsoa, c)) for c in
                                    ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps", "bio_length",
                                     "bio_out_steps", "bio_temperature")})
            lv2 = B.Larvae(lv.lon, lv.lat, lv.z, copy)
            run2 = B.Run(st, DT, lv2)
            run2.n_done = half
    assert (lv2.bsoa.bio_stage >= 2).all()


def test_ts4_egg_without_a_temperature_does_not_develop():
    """GR8 / TS4: an egg in a dry element (nlev_e = 0, beaching off) keeps the column +0.0 over 3 steps; the age and the stage
    steps count; it is marked beached and stays alive (BS9)."""
    st = _settings(G1)
    lon, lat = B.elem_centre(B.ring_element())
    lv = B.Larvae([lon], [lat], [0.0], B.make_bsoa(1, stage=1, length=0.0))
    run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, _field({})))
    for _ in range(3):
        run.step()
    b = lv.bsoa
    assert _bits(b.bio_length[0]) == _bits(0.0) and b.bio_stage[0] == 1 and b.bio_age_steps[0] == 3
    assert b.bio_stage_steps[0] == 3 and b.bio_cause[0] == 2 and lv.status[0] == B.ALIVE


def test_gr9_checkpoint_and_resume_in_mid_egg_stage(tmp_path):
    """GR9 at run level (W10, CPU build): the checkpoint member bio__bio_length holds minus F (in (-1, 0]) and a run resumed
    from it in mid egg stage ends bitwise equal to the unbroken run. TEST INPUT: a = 0.41544 (D-308's a / 10), so that eggs
    hatch within 40 steps of 1200 s."""
    import parcels
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri

    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    cfg = B.write_run_config(tmp_path / "run.toml", biology=B.bio_table(
        egg_duration_a=0.41544, length_hatch_mm=2.2, length_feeding_mm=3.2, **G2))
    rel = p2lib.release_set()[:40]
    half, total = 5, 40

    def run(pset, steps):
        B.run_kelp(pset, cfg, steps=steps)
        s = bi.kelp_biology_state(pset)
        return {c: np.array(getattr(s, c)) for c in ("bio_stage", "bio_age_steps", "bio_stage_steps", "bio_length")}

    def release():
        return B.release_pset(rel[:, 0], rel[:, 1], rel[:, 2])

    unbroken = run(release(), total)
    first = release()
    mid = run(first, half)
    occupied = mid["bio_stage"] > 0
    assert (mid["bio_stage"][occupied] == 1).all() and (mid["bio_length"][occupied] <= 0.0).all()
    assert (mid["bio_length"][occupied] > -1.0).all() and (mid["bio_length"][occupied] < 0.0).any()
    ck = tmp_path / "ck.npz"
    with p2lib.kelp_env(config=cfg):
        kio.write_checkpoint(first, ck, overwrite=True)
    with np.load(ck) as z:
        raw = np.array(z["bio__bio_length"])
    assert B.same_bits(raw, mid["bio_length"]), "bio__bio_length is not the raw column"
    with p2lib.kelp_env(config=cfg):
        second = kio.resume_from_checkpoint(p2lib.make_fieldset(), parcels.Particle, ck)
        second.execute([ri.AdvectionRK4_3D_KELP], dt=DT, runtime=(total - half) * DT, verbose_progress=False)
        s = bi.kelp_biology_state(second)
        resumed = {c: np.array(getattr(s, c)) for c in unbroken}
    for c in unbroken:
        assert B.same_bits(resumed[c], unbroken[c]), c
    assert int((unbroken["bio_stage"] >= 2).sum()) > 0, "no egg hatched: the test is vacuous"
