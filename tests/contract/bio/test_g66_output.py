"""G6.6 output_schema, output_values (tolerances.yaml P6.G6.6 output_schema, output_values: exact; MERGE_SPEC v1.91 BO1-BO6,
BO8, v1.83 BS4, BS5, v1.39 O4, O10, O12). DRAFT (P6-T2b), not frozen.

Two short in-process KELP-path runs on the W10 forcing, continuity + fixw written explicitly (WD5), 3 steps of 1200 s,
outputdt = dt (writes at 0, dt, 2dt, 3dt), the first rows of the G2.1 release set (main subset):
  run LIVE: 8 particles released at 0 and one (id 8) released at 2 dt (a queued larva: a row only from 2 dt, O4, status
            NOT_RELEASED 4 at that row, BO3); growth C1 = 0.5, C2 = 0 mm/d, so the length does not depend on T and is the
            Python recursion of GR1 bitwise; no lethal limit; beaching off; migration and mixing neutral (vmax 0, Kz 0).
  run DEAD: 6 particles; lethal_cold_degc = 60 degC (above any T), D = 0: every larva dies in step 1 (LT5, cause 1, DEAD 5).
TEST INPUTS (recorded): the two tables above (everything else BASE_SETTINGS), dt 1200 s, 3 steps, 8 + 1 and 6 particles.
`bio_temperature` is float32 (T1', D-273 M2): its Arrow type is "float"; NaN bits 0x7FC00000 for a queued / PENDING larva.
Values of the last write are also compared with the accessors `kelp_output_biology` / `kelp_biology_state` (BO3).
"""
from __future__ import annotations

import numpy as np
import pytest

import p2lib
import parcels
import parcels.gpu.bio.interfaces as bi
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri
import _biolib as B

DT = B.DT_S
BIO_COLS = ("bio_stage", "bio_cause", "bio_age_s", "bio_length_mm", "bio_death_t", "bio_temperature")
BASE_COLS = ["t", "z", "y", "x", "particle_id", "kelp_status", "failure_reason"]
BO1_NAMES = BASE_COLS + list(BIO_COLS)
BO1_TYPES = ["double", "float", "float", "float", "int64", "int8", "int8", "int8", "int8", "double", "double", "double", "float"]
C1, HATCH, FEEDING = 0.5, 2.5, 4.5
A_QUICK = 4.1544e-3       # egg_duration_a / 1000: D below one step of 1200 s at W10 temperatures, hatch in step 1


def _live_table():
    return B.bio_table(growth_c1_mm_per_day=C1, growth_c2_mm_per_day_per_degc=0.0, egg_duration_a=A_QUICK)


def _dead_table():
    return B.bio_table(lethal_cold_degc=60.0, lethal_warm_degc=B.INF, lethal_exposure_hours=0.0)


def _run(tmp_path_factory, name, table, n, t_release=None, steps=3):
    d = tmp_path_factory.mktemp(f"g66_{name}")
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    cfg = B.write_run_config(d / "run.toml", biology=table)
    pset = B.bio_pset(n, t_release=t_release)
    out = d / "traj.parquet"
    B.run_kelp(pset, cfg, steps=steps, out=out)
    return {"pset": pset, "out": out, "cfg": cfg, "dir": d}


@pytest.fixture(scope="module")
def live(tmp_path_factory):
    return _run(tmp_path_factory, "live", _live_table(), 9, t_release=[0.0] * 8 + [2 * DT])


@pytest.fixture(scope="module")
def dead(tmp_path_factory):
    return _run(tmp_path_factory, "dead", _dead_table(), 6)


def _rows(run):
    schema, cols = B.read_pq(run["out"])
    assert schema is not None, "no output file"
    return schema, cols


def _row_of(cols, pid, t):
    m = (cols["particle_id"] == pid) & (cols["t"] == t)
    assert m.sum() == 1, f"id {pid} at t {t}: {int(m.sum())} rows"
    return int(np.nonzero(m)[0][0])


# ------------------------------------------------------------------------------------------------- BO1, BO2, BO4
def test_bo1_columns_order_and_arrow_types(live):
    """BO1 (output_schema): default Particle with biology: names [t, z, y, x, particle_id, kelp_status, failure_reason,
    bio_stage, bio_cause, bio_age_s, bio_length_mm, bio_death_t, bio_temperature], types (double, float, float, float, int64,
    int8, int8, int8, int8, double, double, double, float): bio_temperature is float32 (T1', D-273 M2). The interface
    constant lists the same six names in the same order."""
    schema, _ = _rows(live)
    assert schema.names == BO1_NAMES, schema.names
    assert [str(f.type) for f in schema] == BO1_TYPES, [str(f.type) for f in schema]
    assert tuple(kio.OUTPUT_BIOLOGY_COLUMNS) == BIO_COLS


def test_if4_interface_constants_state_bio_temperature_as_float32():
    """IF4 (follow-up, D-273 M2 / D-276 Q5): `kio.OUTPUT_BIOLOGY_COLUMNS["bio_temperature"]` reads "float" (the Arrow name of float32;
    it reads "double" until the integration-engineer's edit) and `parcels.gpu.device.interfaces.BIOLOGY_SLOT_BYTES` lists
    "bio_temperature": 4, the seven fields summing to 24 B (BS10). No run needed."""
    import parcels.gpu.device.interfaces as dev
    assert kio.OUTPUT_BIOLOGY_COLUMNS["bio_temperature"] == "float", kio.OUTPUT_BIOLOGY_COLUMNS["bio_temperature"]
    assert dev.BIOLOGY_SLOT_BYTES.get("bio_temperature") == 4 and sum(dev.BIOLOGY_SLOT_BYTES.values()) == 24, dict(dev.BIOLOGY_SLOT_BYTES)


def test_bo2_field_metadata_strings(live):
    """BO2 (output_schema): the exact field-metadata strings of the six biology columns and of kelp_status with biology
    (flag_values "1 2 3 4 5", flag_meanings "alive beached outside not_released dead"); bio_death_t carries t's units and
    calendar."""
    schema, _ = _rows(live)
    expect = {
        "bio_stage": {"long_name": "larval stage", "flag_values": "0 1 2 3",
                      "flag_meanings": "dead egg yolk_sac_larva feeding_larva"},
        "bio_cause": {"long_name": "cause of death", "flag_values": "0 1 2 3",
                      "flag_meanings": "none lethal_temperature beached left_domain"},
        "bio_age_s": {"long_name": "age since release", "units": "s"},
        "bio_length_mm": {"long_name": "larval length", "units": "mm"},
        "bio_temperature": {"long_name": "temperature used by the larva's last biology step", "units": "degC"},
        "kelp_status": {"long_name": "KELP particle status", "flag_values": "1 2 3 4 5",
                        "flag_meanings": "alive beached outside not_released dead"},
    }
    for name, want in expect.items():
        got = B.field_meta(schema, name)
        assert got is not None and {k: got.get(k) for k in want} == want, (name, got)
    tmeta = B.field_meta(schema, "t")
    dmeta = B.field_meta(schema, "bio_death_t")
    assert dmeta.get("long_name") == "time of death"
    for k in ("units", "calendar"):
        if k in tmeta:
            assert dmeta.get(k) == tmeta[k], f"bio_death_t {k} must equal t's"
    assert "units" in tmeta, "precondition: t has units"
    assert B.field_meta(schema, "failure_reason") is not None


def test_bo4_schema_metadata_key_kelp_biology_follows_the_output_metadata_keys(live):
    """BO4 (output_schema): the schema metadata keys are the stock keys, then OUTPUT_METADATA_KEYS, then `kelp_biology` last
    (constant OUTPUT_BIOLOGY_METADATA_KEY); its value is biology_settings_json of the resolved table, and its json.loads
    equals the same call for kelp_run_config(pset).biology."""
    import json
    schema, _ = _rows(live)
    meta = B.schema_meta(schema)
    keys = list(meta)
    assert kio.OUTPUT_BIOLOGY_METADATA_KEY == "kelp_biology"
    assert keys[-1] == "kelp_biology" and tuple(keys[-1 - len(kio.OUTPUT_METADATA_KEYS):-1]) == tuple(kio.OUTPUT_METADATA_KEYS), keys
    resolved = bi.resolve_biology_table(_live_table())
    assert meta["kelp_biology"] == bi.biology_settings_json(resolved)
    assert json.loads(meta["kelp_biology"]) == json.loads(bi.biology_settings_json(ri.kelp_run_config(live["pset"]).biology))


def test_bo1_the_file_of_a_run_without_biology_is_todays_file(tmp_path):
    """BS14 (3) with BO1: a run with the same config without [biology] writes exactly the 7 columns and the keys of
    OUTPUT_METADATA_KEYS, `kelp_status` flag metadata "1 2 3 4" (no `kelp_biology`)."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    cfg = B.write_run_config(tmp_path / "off.toml")
    pset = B.bio_pset(3)
    out = tmp_path / "off.parquet"
    B.run_kelp(pset, cfg, steps=2, out=out)
    schema, _ = B.read_pq(out)
    assert schema.names == BASE_COLS
    meta = B.schema_meta(schema)
    assert "kelp_biology" not in meta and list(meta)[-len(kio.OUTPUT_METADATA_KEYS):] == list(kio.OUTPUT_METADATA_KEYS)
    assert B.field_meta(schema, "kelp_status")["flag_values"] == "1 2 3 4"
    assert bi.kelp_biology_state(pset) is None, "a set without biology has no biology object"


# ------------------------------------------------------------------------------------------------- BO3, BO8 values
def test_bo3_live_rows_equal_the_formulas_and_the_accessors(live):
    """BO3 (output_values): per row of the LIVE run: at the write t = n*dt after release the larva has bio_age_s n*dt
    (float64, exact), bio_length_mm equal to the GR1 recursion from the hatching step on, bitwise (C2 = 0), stage by length (GR4), cause 0, bio_death_t
    NaN while stage > 0, kelp_status 1 after release; the row at t = t_release is (kelp_status 4, failure_reason 0) (O3 /
    O4; BO3 "Rows: O4 unchanged") and holds the release values (stage 1, length 0.0, age 0, T NaN bits 0x7FC00000),
    for the larvae released at 0 (t = 0 write) as for the queued larva (id 8, released at 2 dt, first row at 2 dt); row count 8 x 4 + 2; and at the LAST write every biology value equals `kelp_output_biology` bitwise (and the
    stored float32 of `kelp_biology_state`)."""
    _, c = _rows(live)
    ids = np.arange(9)
    assert len(c["t"]) == 8 * 4 + 2, f"rows: {len(c['t'])}"
    ref = np.array(B.growth_recursion(HATCH, [0.0] * 3, C1, 0.0, 10.0, DT / 86400.0))
    for pid in ids:
        t_rel = 0.0 if pid < 8 else 2 * DT
        for k in range(4):
            t = k * DT
            if t < t_rel:
                continue
            r = _row_of(c, pid, t)
            n = int(round((t - t_rel) / DT))
            if n == 0:
                # D-296 M2; MERGE_SPEC v1.39 O3 / O4, v1.91 BO3 ("Rows: O4 unchanged"): the row at t = t_release is
                # (NOT_RELEASED 4, NONE 0), for every larva
                assert c["kelp_status"][r] == 4 and c["failure_reason"][r] == 0, (pid, t)
            else:
                assert c["kelp_status"][r] == 1 and c["failure_reason"][r] == 0
            length = 0.0 if n == 0 else float(ref[n - 1])
            assert c["bio_age_s"][r] == n * DT and c["bio_cause"][r] == 0
            assert c["bio_length_mm"].view(np.uint64)[r] == np.float64(length).view(np.uint64), (pid, t)
            assert c["bio_stage"][r] == (1 if n == 0 else 2 if length < FEEDING else 3)
            assert np.isnan(c["bio_death_t"][r]), "bio_death_t is NaN while bio_stage > 0"
            tb = B.bits32(c["bio_temperature"][r:r + 1])[0]
            if n == 0:
                assert tb == B.NAN32_BITS, f"id {pid} t {t}: release / queued value must be the float32 NaN constant"
            else:
                assert np.isfinite(c["bio_temperature"][r]) and abs(float(c["bio_temperature"][r])) < 100.0
    # the last write against the accessors
    last = 3 * DT
    sel = np.nonzero(c["t"] == last)[0]
    pid = c["particle_id"][sel].astype(np.int64)
    acc = bi.kelp_output_biology(live["pset"], pid)
    assert tuple(acc) == BIO_COLS
    for name in BIO_COLS:
        a, f = np.asarray(acc[name]), c[name][sel]
        assert a.dtype == f.dtype or name == "bio_temperature", (name, a.dtype, f.dtype)
        if name == "bio_temperature":
            assert a.dtype == np.float32 and np.array_equal(B.bits32(a), B.bits32(f)), name
        elif f.dtype == np.float64:
            assert np.array_equal(a.view(np.uint64), f.view(np.uint64)), name
        else:
            assert np.array_equal(a, f), name
    state = bi.kelp_biology_state(live["pset"])
    assert state.bio_temperature.dtype == np.float32 and state.bio_length.dtype == np.float64


def test_bo3_bo8_dead_larvae_are_written_at_every_write_with_frozen_values(dead):
    """BO3 / BO8 / BS4 / BS5 (output_values): in the DEAD run every larva has a row at each of the 4 writes (24 rows); at
    t = 0, the release row, it is (kelp_status 4, failure_reason 0) (O3 / O4, BO3) with stage 1, age 0, death_t NaN; at t >= dt: bio_stage 0, bio_cause 1, kelp_status 5, failure_reason 0,
    bio_age_s dt (the death step counted, BS8 (2)), bio_length_mm 0.0 (a dead egg, GR9), bio_death_t ==
    t_release + 1 x dt = 1200.0 exactly, position and every biology value bitwise equal across the three later writes;
    bio_temperature is the killing T: finite, equal bits at the three later writes."""
    _, c = _rows(dead)
    assert len(c["t"]) == 6 * 4
    for pid in range(6):
        r0 = _row_of(c, pid, 0.0)
        assert c["bio_stage"][r0] == 1 and c["bio_age_s"][r0] == 0.0 and np.isnan(c["bio_death_t"][r0])
        # D-296 M2; MERGE_SPEC v1.39 O3 / O4, v1.91 BO3 ("Rows: O4 unchanged"): the release row is (NOT_RELEASED 4, NONE 0)
        assert c["kelp_status"][r0] == 4 and c["failure_reason"][r0] == 0, pid
        r1 = _row_of(c, pid, DT)
        assert c["bio_stage"][r1] == 0 and c["bio_cause"][r1] == 1 and c["kelp_status"][r1] == 5 and c["failure_reason"][r1] == 0
        assert c["bio_age_s"][r1] == DT and c["bio_length_mm"][r1] == 0.0 and c["bio_death_t"][r1] == 0.0 + 1 * DT
        assert np.isfinite(c["bio_temperature"][r1])
        for k in (2, 3):
            rk = _row_of(c, pid, k * DT)
            for name in ("z", "y", "x", "kelp_status", "failure_reason", "bio_stage", "bio_cause", "bio_age_s",
                         "bio_length_mm", "bio_death_t"):
                a, b = c[name][r1:r1 + 1], c[name][rk:rk + 1]
                a, b = (a.view(np.uint64), b.view(np.uint64)) if a.dtype == np.float64 else \
                       (B.bits32(a), B.bits32(b)) if a.dtype == np.float32 else (a, b)
                assert np.array_equal(a, b), f"id {pid}: {name} changed after the death (write {k})"
            assert B.bits32(c["bio_temperature"][r1:r1 + 1])[0] == B.bits32(c["bio_temperature"][rk:rk + 1])[0]
    state = bi.kelp_biology_state(dead["pset"])
    assert (state.bio_stage[:6] == 0).all() and (state.bio_cause[:6] == 1).all()
    assert (ri.kelp_state(dead["pset"]).kelp_status[:6] == 5).all()


def test_bo8_bio_temperature_is_water_valued_and_never_a_land_value(live):
    """BO8 (output_values): every finite bio_temperature of a living row after a step is a plausible water value (no land
    fill 999, no value above 100 degC) and a float32; the column dtype in the file is float32."""
    _, c = _rows(live)
    assert c["bio_temperature"].dtype == np.float32
    fin = c["bio_temperature"][np.isfinite(c["bio_temperature"])]
    assert fin.size > 0 and (np.abs(fin) < 100.0).all()


# ------------------------------------------------------------------------------------------------- BO5, BO6
def test_bo5_a_pclass_variable_named_bio_stage_is_refused_with_biology_and_accepted_without(tmp_path):
    """BO5 (output_schema): with [biology] a pclass Variable whose name starts with `bio_` is refused before any output
    (ValueError naming it; extends O12): `bio_stage` and `bio_custom`; no file exists afterwards. Without [biology] the same
    Variable is an ordinary user Variable (BS14: nothing changes) and appears in the file."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    cfg = B.write_run_config(tmp_path / "on.toml", biology=B.bio_table())
    for name in ("bio_stage", "bio_custom"):
        pclass = parcels.Particle.add_variable(parcels.Variable(name, dtype=np.int8, initial=0))
        rel = p2lib.release_set()[:3]
        pset = parcels.ParticleSet(fieldset=p2lib.shared_fieldset(), pclass=pclass, x=rel[:, 0].copy(), y=rel[:, 1].copy(),
                                   z=rel[:, 2].copy())
        out = tmp_path / f"{name}.parquet"
        with pytest.raises(ValueError) as ei:
            B.run_kelp(pset, cfg, steps=1, out=out)
        assert name in str(ei.value), str(ei.value)
        assert not out.exists(), "a refusal leaves no output file (O6 (1))"
    off = B.write_run_config(tmp_path / "off.toml")
    pclass = parcels.Particle.add_variable(parcels.Variable("bio_stage", dtype=np.int8, initial=0))
    rel = p2lib.release_set()[:3]
    pset = parcels.ParticleSet(fieldset=p2lib.shared_fieldset(), pclass=pclass, x=rel[:, 0].copy(), y=rel[:, 1].copy(),
                               z=rel[:, 2].copy())
    out = tmp_path / "off_ok.parquet"
    B.run_kelp(pset, off, steps=1, out=out)
    assert "bio_stage" in B.read_pq(out)[0].names


def test_bo6_stock_tooling_opens_the_biology_file(live, tmp_path):
    """BO6 / O10 (output_schema): in the oracle env, stock `parcels.read_particlefile` (decode_times True and False) and
    pyarrow open the file with every column (the biology ones included) and its row count; t = 0 decodes to
    2013-10-01T12:00:00; the oracle-env pyarrow types equal the fork-env schema's."""
    schema, c = _rows(live)
    d = B.oracle_dump(live["out"], tmp_path / "dump.json")
    assert d["ok"], d.get("error")
    for key in ("decoded", "raw"):
        assert d[key]["columns"] == schema.names and d[key]["n_rows"] == len(c["t"]), key
    assert d["decoded"]["t_first"].startswith("2013-10-01T12:00:00")
    assert d["pyarrow"]["columns"] == schema.names and d["pyarrow"]["types"] == [str(t) for t in schema.types]
