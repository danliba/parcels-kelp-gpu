"""Astronomical day / night with v_max > 0 through the GPU RUN PATH (ParticleSet.execute, PARCELS_KELP_DEVICE=cuda)
(MERGE_SPEC v1.88 SN2, SN3, DV1-DV6, v1.93 VG7, v1.82 MB3, MB5, v1.83 BS10, BS12, v1.95 IF5 (1)). P6-T2q, not frozen.

Run (TEST INPUTS): Wc (continuity + fixw, explicit), W10 fieldset, clock origin 2013-10-01 12:00 UTC, 300 larvae of the G2.1
release set with seeded depths in [0, 40] m, dt 1200 s, 108 steps (36 h: the UTC date change to 10-02, two sunsets and one
sunrise in Peru; the last step's t_end is 00:00 UTC of 10-03, a second date change). v2.02 (D-308; changed P6-T2v): a larva is
released as an egg (L = 0) and hatches by temperature. TEST INPUT egg_duration_a = 0.08 h (D-308: 4.1544; b, c, d, i as D-308),
so D(T) is about 1 h and eggs hatch in the first few steps; feeding length just above the hatch length and growth 1 mm/d with
T_thres -5 degC, so that the larvae feed (stage 3) at hatching; day depth 25 m, night depth 5 m, v_max 0.002 m/s (2.4 m per
step); no lethal range, no beaching, Kz 0.
The resume runs checkpoint at step 30 (22:00 UTC, before the date change).

The sun table is compared only with the code's own `sun_table`, never with F-SUN: nothing here depends on SN1's formula.
"""
import datetime

import numpy as np
import pytest

import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as BL
import _bglib as G

STEPS = 108
CHECKPOINT = 30
ZENITH = 90.833
ORIGIN = datetime.datetime(2013, 10, 1, 12, 0, 0)      # record 0 of W10 (checked against the fieldset in the run)
DATE_CHANGE_STEP = 35                                  # the first step whose t_end falls on 2013-10-02 (t_end = 43200 s)


def _table() -> dict:
    return BL.bio_table(egg_duration_a=0.08, length_hatch_mm=1.0001, length_feeding_mm=1.0002, growth_c1_mm_per_day=1.0,
                        growth_c2_mm_per_day_per_degc=0.0, growth_t_thres_degc=-5.0, migration_depth_by="fixed",
                        day_depth_m=25.0, night_depth_m=5.0, vmax_m_per_s=0.002, daynight_mode="astronomical",
                        sun_zenith_deg=ZENITH, sunrise_utc_h=None, sunset_utc_h=None)


def _date_of(t_end: float) -> datetime.date:
    return (ORIGIN + datetime.timedelta(seconds=t_end)).date()


@pytest.fixture(scope="module")
def children(tmp_path_factory):
    out = tmp_path_factory.mktemp("runpath_sun")
    return out, G.run_path_children(out, _table(), STEPS, CHECKPOINT)


@pytest.fixture(scope="module")
def captured(tmp_path_factory):
    """Returns a function that runs the captured run once (inside the test, so that a refusal is the test's own failure)."""
    cache = {}

    def run():
        if cache:
            return cache
        cfg = BL.write_run_config(tmp_path_factory.mktemp("runpath_sun_cap") / "cfg.toml", biology=_table(), **G.WC)
        fs = p2lib.make_fieldset()
        tables = {}

        def host_table(d):
            if d not in tables:
                t_date_start = (datetime.datetime.combine(d, datetime.time()) - ORIGIN).total_seconds()
                tables[d] = bi.sun_table(BL.mesh(), d, ZENITH, t_date_start)
            return tables[d]

        def inspect(launch, scalars):
            d = _date_of(scalars.t_end)
            h = host_table(d)
            return {"date": d, "sun_date": launch.tables.sun_date, "sun": h,
                    "table_bad": (G.n_bits(G.host(launch.tables.sunrise), h.sunrise),
                                  G.n_bits(G.host(launch.tables.sunset), h.sunset))}

        with G.captured_steps(inspect) as records:
            G.execute_gpu(fs, cfg, STEPS)
        cache.update(records=records, tables=tables, origin=np.datetime64(fs.time_interval.left, "s"))
        return cache

    return run


def _check_shape(r):
    assert r["origin"] == np.datetime64("2013-10-01T12:00:00", "s"), r["origin"]
    steps = r["records"]
    assert len(steps) == STEPS, f"{len(steps)} biology launches seen for {STEPS} steps"
    assert [c["scalars"].t_end for c in steps] == [(n + 1) * G.DT for n in range(STEPS)]
    assert steps[DATE_CHANGE_STEP - 1]["date"] == datetime.date(2013, 10, 1)
    assert steps[DATE_CHANGE_STEP]["date"] == datetime.date(2013, 10, 2)


def _is_day(c) -> np.ndarray:
    """SN3 with the code's own table of the step's date, at each row's end element (no element: night)."""
    ej = np.asarray(BL.smesh().elem_ji)
    e = c["elem_end"]
    j, i = ej[np.maximum(e, 0), 0], ej[np.maximum(e, 0), 1]
    t = c["scalars"].t_end
    with np.errstate(invalid="ignore"):
        lit = (c["sun"].sunrise[:, j, i] <= t) & (t < c["sun"].sunset[:, j, i])
    return lit.any(axis=0) & (e >= 0)


# ---------------------------------------------------------------------------------------------- resume and ledger (children)
def test_sn2_run_path_resume_before_the_date_change_equals_unbroken_bitwise_per_id(children):
    """BS12 / SN2 (the table is rebuilt at a resume): checkpoint at step 30 (before 00:00 UTC), end at step 108: every SoA
    and biology column equals the unbroken run per particle_id, bit for bit."""
    out, res = children
    assert not G.children_problems(res), G.children_problems(res)
    a = G.by_id(G.load_npz(out / f"A_s{STEPS}.npz"))
    c = G.by_id(G.load_npz(out / f"C_s{STEPS}.npz"))
    assert np.array_equal(a["particle_id"], c["particle_id"])
    bad = {k: G.n_bits(c[k], a[k]) for k in G.RESUME_COLUMNS}
    assert not any(bad.values()), f"resumed differs from unbroken: {bad}"
    feeding = int((a["bio__bio_stage"] == 3).sum())
    assert feeding > 0.5 * G.RUN_PATH_N, f"only {feeding} feeding larvae at the end: migration is not exercised"


def test_bs10_run_path_device_ledger_equals_the_plan_in_astronomical_mode(children):
    """BS10 / IF5 (1) (ledger == plan, P4.G4.4; soa_bytes = 67 per slot with biology) for the unbroken run and the resumed
    run."""
    out, res = children
    assert not G.children_problems(res), G.children_problems(res)
    for tag in ("A", "C"):
        info = G.child_info(out, tag)
        plan, led = info["plan"], info["ledger"]
        assert plan["soa_bytes"] == 67 * plan["capacity"]
        assert led["peak_bytes"] == plan["total_bytes"], f"{tag}: ledger peak {led['peak_bytes']} != plan {plan['total_bytes']}"
        assert led["current_bytes"] == sum(led["by_tag"].values()) <= led["peak_bytes"]


# ---------------------------------------------------------------------------------------------- the run, step by step
def test_sn2_run_path_device_table_equals_the_host_sun_table_of_the_date_of_t_end_at_every_step(captured):
    """SN2: after every step the device's sunrise / sunset are the host `sun_table` of the UTC date of t_end, bit for bit,
    before and after the date change."""
    r = captured()
    _check_shape(r)
    steps, tables = r["records"], r["tables"]
    d1, d2 = datetime.date(2013, 10, 1), datetime.date(2013, 10, 2)
    assert {d1, d2} <= set(tables)
    assert G.n_bits(tables[d1].sunrise, tables[d2].sunrise) > 0, "the two dates' tables are equal: the test sees nothing"
    bad = [(n, c["date"], c["sun_date"], c["table_bad"]) for n, c in enumerate(steps)
           if c["sun_date"] != c["date"] or c["table_bad"] != (0, 0)]
    assert not bad, f"{len(bad)} steps with another table on the device: (step, date, sun_date, mismatches) {bad[:5]}"


def test_sn3_run_path_biology_kernel_equals_the_cpu_twin_on_the_captured_state_at_every_step(captured, record_property):
    """MB5 / VG7 replay rule on the run path: at every step (both sides of the date change, of the sunrise and of the
    sunsets) the CPU twin on the captured state gives the GPU's z, codes and biology columns bit for bit. Non-vacuous:
    feeding larvae whose day / night flag flips (SN3 on the code's own table) swim, up at a sunset and down at a sunrise,
    also on the second date (DV1-DV4)."""
    assert not G.nan_rule_problems()
    r = captured()
    _check_shape(r)
    tracers = {}

    def tracer(idx):
        if idx not in tracers:
            tracers[idx] = bi.build_record_tracer(str(p2lib.W10["T"]), "votemper", idx, BL.mesh())
        return tracers[idx]

    # RW4 with Kc = 0: every denominator is zero, so dt_max = +inf and n = 1 in every column (task 3 does not need
    # `kz_substeps`, which BUILD task 4 builds)
    nsub = np.ones(np.asarray(BL.mesh().nlev).shape, np.int32)
    mism, first, pairs = {}, None, 0
    swam = {(d, way): 0 for d in (1, 2, 3) for way in ("sunrise_down", "sunset_up")}   # 3: the last step, t_end 00:00 on 10-03
    lit_before = {}
    for n, c in enumerate(r["records"]):
        sc = c["scalars"]
        m, rows = G.replay_step(c, tracer(sc.idx_a), tracer(sc.idx_b), None, None, nsub, c["sun"])
        pairs += rows
        for k, v in m.items():
            mism[k] = mism.get(k, 0) + v
            if v and first is None:
                first = (n, k, v)
        lit = _is_day(c)
        was = np.array([lit_before.get(int(p), bool(v)) for p, v in zip(c["particle_id"], lit)])
        feeding = c["pre_bio_stage"] == 3
        day = c["date"].day
        swam[(day, "sunrise_down")] += int((feeding & lit & ~was & (c["post_z"] > c["z"])).sum())
        swam[(day, "sunset_up")] += int((feeding & ~lit & was & (c["post_z"] < c["z"])).sum())
        lit_before.update((int(p), bool(v)) for p, v in zip(c["particle_id"], lit))
    record_property("step_particle_pairs", pairs)
    record_property("swam_at_a_flip_by_date_and_kind", {f"2013-10-0{d} {w}": v for (d, w), v in swam.items()})
    assert not any(mism.values()), f"CPU twin differs from the GPU run path: {mism}; first (step, column, rows) {first}"
    assert pairs > 0.8 * G.RUN_PATH_N * STEPS
    for key in ((1, "sunset_up"), (2, "sunrise_down"), (2, "sunset_up")):
        assert swam[key] > 0, f"no feeding larva swam to another depth at {key}: {swam}"
