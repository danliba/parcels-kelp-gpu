"""Vertical random walk through the GPU RUN PATH (ParticleSet.execute, PARCELS_KELP_DEVICE=cuda), constant Kz > 0 and Kz
file mode over a Kz record change (MERGE_SPEC v1.89 RW3, RW4, KZ2, KZ6-KZ8, v1.93 VG7, v1.82 MB3, MB5, v1.83 BS10, BS12,
v1.95 IF5 (1)). P6-T2q, not frozen. The capturing tests read the step's state during a run (allowed for these tests: D-309 T1).

Run (TEST INPUTS): Wc (continuity + fixw, explicit), W10 fieldset (records 24 h apart from 2013-10-01 12:00 UTC), 300 larvae of
the G2.1 release set with seeded depths in [0, 40] m, dt 1200 s, 90 steps (the bracket changes from records (0, 1) to (1, 2)
at step 72), clock day / night, v_max 0, no lethal range, no beaching. The resume runs checkpoint at step 60.
Constant mode: Kc 1e-3 m^2/s. File mode: a synthetic scratch file (pytest tmp), one record per W10 record, votkeavt float32
(time_counter, depthw, y, x), 1e-3 * (1 + 0.2 * record) m^2/s in water, _FillValue 1e20 at land and below the floor.
"""
import netCDF4
import numpy as np
import pytest

import p2lib
import parcels.gpu.bio.interfaces as bi
import _biolib as BL
import _bglib as G

STEPS = 90
CHECKPOINT = 60
RECORD_CHANGE_STEP = 72
KC = 1.0e-3
MODES = ("constant", "file")


def _write_kz(path):
    m = BL.mesh()
    K, ny, nx = m.e3t.shape
    water = np.arange(K)[:, None, None] < m.nlev[None]
    with netCDF4.Dataset(p2lib.W10["T"]) as src, netCDF4.Dataset(path, "w") as dst:
        t = src["time_counter"]
        t.set_auto_maskandscale(False)
        for name, size in (("time_counter", len(t)), ("depthw", K), ("y", ny), ("x", nx)):
            dst.createDimension(name, size)
        tv = dst.createVariable("time_counter", t.dtype, ("time_counter",))
        tv.setncatts({a: t.getncattr(a) for a in t.ncattrs() if a != "_FillValue"})
        tv[:] = t[:]
        v = dst.createVariable("votkeavt", "f4", ("time_counter", "depthw", "y", "x"), fill_value=np.float32(1.0e20),
                               zlib=True, complevel=1)
        v.set_auto_maskandscale(False)
        for r in range(len(t)):
            v[r] = np.where(water, np.float32(1.0e-3 * (1.0 + 0.2 * r)), np.float32(1.0e20))
    return path


@pytest.fixture(scope="module")
def kz_path(tmp_path_factory):
    return _write_kz(tmp_path_factory.mktemp("runpath_kz_file") / "kz_scratch.nc")


def _table(mode, kz_path) -> dict:
    if mode == "constant":
        return BL.bio_table(kz_constant_m2_per_s=KC)
    return BL.bio_table(kz_source="file", kz_constant_m2_per_s=None, kz_file=str(kz_path), kz_variable="votkeavt")


@pytest.fixture(scope="module")
def children(tmp_path_factory, kz_path):
    cache = {}

    def run(mode):
        if mode not in cache:
            out = tmp_path_factory.mktemp(f"runpath_kz_{mode}")
            cache[mode] = (out, G.run_path_children(out, _table(mode, kz_path), STEPS, CHECKPOINT))
        return cache[mode]

    return run


@pytest.fixture(scope="module")
def captured(tmp_path_factory, kz_path):
    """Returns a function that runs the captured run of a mode once (inside the test, so that a refusal is its failure)."""
    cache = {}

    def run(mode):
        if mode in cache:
            return cache[mode]
        table = _table(mode, kz_path)
        cfg = BL.write_run_config(tmp_path_factory.mktemp(f"runpath_kz_cap_{mode}") / "cfg.toml", biology=table, **G.WC)
        settings = bi.resolve_biology_table(table)
        constants = bi.biology_constants(settings, G.DT)
        records_of, host_nsub = {}, []

        def record(idx):
            if idx not in records_of:
                records_of[idx] = bi.build_kz_record(str(kz_path), "votkeavt", idx, BL.mesh(), constants, settings)
            return records_of[idx]

        def inspect(launch, scalars):
            if mode == "constant":
                if not host_nsub:
                    host_nsub.append(G.constant_nsub(KC, settings, G.DT))
                return {"nsub": host_nsub[0], "kz": (None, None), "has_slots": launch.kz_a is not None,
                        "device_bad": G.n_bits(G.host(launch.tables.kz_nsub_const), host_nsub[0])}
            bad, held = 0, []
            for slot, idx in ((launch.kz_a, scalars.idx_a), (launch.kz_b, scalars.idx_b)):
                rec = record(idx)
                held.append(int(slot.record))
                bad += G.n_bits(G.host(slot.kz), rec.kz) + G.n_bits(G.host(slot.kz_nsub), rec.kz_nsub)
            return {"nsub": None, "kz": (record(scalars.idx_a), record(scalars.idx_b)), "held": tuple(held), "device_bad": bad}

        with G.captured_steps(inspect) as steps:
            G.execute_gpu(p2lib.make_fieldset(), cfg, STEPS)
        cache[mode] = {"steps": steps, "kz_records": records_of}
        return cache[mode]

    return run


def _check_shape(r):
    steps = r["steps"]
    assert len(steps) == STEPS, f"{len(steps)} biology launches seen for {STEPS} steps"
    assert [(c["scalars"].idx_a, c["scalars"].idx_b) for c in (steps[0], steps[RECORD_CHANGE_STEP])] == [(0, 1), (1, 2)]


# ---------------------------------------------------------------------------------------------- resume and ledger (children)
@pytest.mark.parametrize("mode", MODES)
def test_bs12_run_path_random_walk_resume_equals_unbroken_bitwise_per_id(children, mode):
    """BS12 (file mode: across a ring of records, KZ7): checkpoint at step 60, end at step 90: every SoA and biology column
    equals the unbroken run per particle_id, bit for bit."""
    out, res = children(mode)
    assert not G.children_problems(res), G.children_problems(res)
    a = G.by_id(G.load_npz(out / f"A_s{STEPS}.npz"))
    c = G.by_id(G.load_npz(out / f"C_s{STEPS}.npz"))
    assert np.array_equal(a["particle_id"], c["particle_id"])
    bad = {k: G.n_bits(c[k], a[k]) for k in G.RESUME_COLUMNS}
    assert not any(bad.values()), f"resumed differs from unbroken: {bad}"


@pytest.mark.parametrize("mode", MODES)
def test_bs10_run_path_random_walk_device_ledger_equals_the_plan(children, mode):
    """BS10 / IF5 (1): ledger peak == plan total (unbroken and resumed run); file mode lists "kz" in the plan's tracers."""
    out, res = children(mode)
    assert not G.children_problems(res), G.children_problems(res)
    for tag in ("A", "C"):
        info = G.child_info(out, tag)
        plan, led = info["plan"], info["ledger"]
        assert ("kz" in plan["tracers"]) == (mode == "file"), plan["tracers"]
        assert plan["soa_bytes"] == 67 * plan["capacity"]
        assert led["peak_bytes"] == plan["total_bytes"], f"{tag}: ledger peak {led['peak_bytes']} != plan {plan['total_bytes']}"
        assert led["current_bytes"] == sum(led["by_tag"].values()) <= led["peak_bytes"]


def test_kz7_run_path_plan_adds_the_kz_bytes_per_ring_slot(children):
    """KZ7: file mode adds 4 K ny nx + 4 ny nx B per ring slot to the plan's ring bytes (ring depth 3 or 4, v1.51 AS2)."""
    plans = {}
    for mode in MODES:
        out, res = children(mode)
        assert not G.children_problems(res), G.children_problems(res)
        plans[mode] = G.child_info(out, "A")["plan"]
    K, ny, nx = BL.mesh().e3t.shape
    added = plans["file"]["ring_bytes"] - plans["constant"]["ring_bytes"]
    assert added in (3 * (4 * K + 4) * ny * nx, 4 * (4 * K + 4) * ny * nx), added


# ---------------------------------------------------------------------------------------------- the run, step by step
@pytest.mark.parametrize("mode", MODES)
def test_kz7_run_path_device_kz_equals_the_host_arrays_at_every_step(captured, mode):
    """Constant mode (RW3, RW4, KZ7): the static device sub-step array is the host `kz_substeps` of Kc, bit for bit. File
    mode (KZ7, KZ8): at every step the launch's two slots hold the bracket's records idx_a / idx_b and their `kz` and
    `kz_nsub` are the host `build_kz_record` arrays, bit for bit, before and after the record change."""
    r = captured(mode)
    _check_shape(r)
    steps = r["steps"]
    bad = [(n, c["device_bad"]) for n, c in enumerate(steps) if c["device_bad"]]
    assert not bad, f"{len(bad)} steps with other Kz data on the device: {bad[:5]}"
    if mode == "file":
        wrong = [(n, c["held"]) for n, c in enumerate(steps) if c["held"] != (c["scalars"].idx_a, c["scalars"].idx_b)]
        assert not wrong, f"slots hold other records: (step, held) {wrong[:5]}"
        recs = r["kz_records"]
        assert {0, 1, 2} <= set(recs) and G.n_bits(recs[0].kz, recs[1].kz) > 0, "no visible record change"
    else:
        assert not any(c["has_slots"] for c in steps), "constant mode passes no Kz slot (BiologyLaunch.kz_a)"


@pytest.mark.parametrize("mode", MODES)
def test_rw_run_path_biology_kernel_equals_the_cpu_twin_on_the_captured_state_at_every_step(captured, mode, record_property):
    """MB5 / VG7 replay rule on the run path: at every step (both sides of the record change) the CPU twin on the captured
    state gives the GPU's z, codes and biology columns bit for bit. Non-vacuous: the walk moves most larvae (RW7)."""
    assert not G.nan_rule_problems()
    r = captured(mode)
    _check_shape(r)
    tracers = {}

    def tracer(idx):
        if idx not in tracers:
            tracers[idx] = bi.build_record_tracer(str(p2lib.W10["T"]), "votemper", idx, BL.mesh())
        return tracers[idx]

    mism, first, pairs, moved = {}, None, 0, 0
    dz_moved, ids_moved, ids_seen = [], set(), set()          # reported only: v_max 0, so a biology change of z is the walk
    for n, c in enumerate(r["steps"]):
        sc = c["scalars"]
        m, rows = G.replay_step(c, tracer(sc.idx_a), tracer(sc.idx_b), c["kz"][0], c["kz"][1], c["nsub"], None)
        pairs += rows
        moved += int((c["post_z"] != c["z"]).sum())
        hit = c["post_z"] != c["z"]
        dz_moved.append(np.abs(c["post_z"][hit].astype(np.float64) - c["z"][hit].astype(np.float64)))
        ids_moved.update(c["particle_id"][hit].tolist())
        ids_seen.update(c["particle_id"].tolist())
        for k, v in m.items():
            mism[k] = mism.get(k, 0) + v
            if v and first is None:
                first = (n, k, v)
    dz_all = np.concatenate(dz_moved) if dz_moved else np.zeros(0)
    record_property("walk_larvae_moved_of_seen", [len(ids_moved), len(ids_seen)])
    record_property("walk_larva_steps_moved_of_all", [moved, pairs])
    if dz_all.size:
        record_property("walk_abs_dz_per_step_m_median_mean_p95_max",
                        [float(np.median(dz_all)), float(dz_all.mean()), float(np.percentile(dz_all, 95)), float(dz_all.max())])
    assert not any(mism.values()), f"CPU twin differs from the GPU run path: {mism}; first (step, column, rows) {first}"
    assert pairs > 0.8 * G.RUN_PATH_N * STEPS
    assert moved > 0.3 * pairs, f"only {moved} of {pairs} larva-steps moved by biology: the walk is not exercised"
