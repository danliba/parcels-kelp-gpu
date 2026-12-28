"""Tests of the Exp B prototype scripts (P6-B6p). CPU only.

    orchestra/bin/run python -m pytest bench/expb/test_expb.py
    orchestra/bin/run python bench/expb/test_expb.py write-dummy <path> [larvae]     # DUMMY settings for a smoke run

EVERY BIOLOGY VALUE IN THIS FILE IS A DUMMY TEST INPUT. None of them is a choice for Exp B.
"""
import json
import sys
import tomllib
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import expb_lib as lib  # noqa: E402
import report_expb  # noqa: E402
import report_g1g2  # noqa: E402
import report_proto  # noqa: E402
import run_expb  # noqa: E402

DUMMY = {   # DUMMY VALUES, TESTS ONLY
    "offshore_from": '"nearest_land"', "release_days": '["2013-10-02"]', "release_hours_utc": "[0, 6]",
    "seed": "12345", "lifetime_days": "20", "output_interval_h": "4",
    "egg_duration_a": "2.0", "egg_duration_b_per_degc": "0.05", "egg_duration_c": "0.1", "egg_duration_d": "1.0",
    "egg_duration_i": "5", "length_hatch_mm": "1.05", "length_feeding_mm": "1.1",
    "growth_c1_mm_per_day": "0.5", "growth_c2_mm_per_day_per_degc": "0.01", "growth_t_thres_degc": "10.0",
    "lethal_class_by": '"none"', "lethal_cold_degc": "17.0", "lethal_warm_degc": "30.0", "lethal_exposure_hours": "2.0",
    "beaching": "true", "migration_depth_by": '"fixed"', "day_depth_m": "30.0", "night_depth_m": "5.0",
    "vmax_m_per_s": "0.001", "daynight_mode": '"clock"', "sunrise_utc_h": "11.0", "sunset_utc_h": "23.0",
    "kz_substep_c_curv": "0.1", "kz_substep_c_jump": "0.5", "kz_substep_max": "8",
}
UNUSED = ("lethal_class_bounds", "migration_age_bounds_days", "sun_zenith_deg")


def dummy_text(**over) -> str:
    """expb.example.toml with every SET_ME replaced by a DUMMY value; over: key -> TOML text (None deletes the line)."""
    values = {**DUMMY, **{k: None for k in UNUSED}, **over}
    out = ["# DUMMY VALUES FOR TESTS ONLY. NOT the Exp B settings."]
    for line in (HERE / "expb.example.toml").read_text().splitlines():
        key = line.split("=")[0].strip()
        if not line.startswith("#") and "=" in line and key in values:
            if values[key] is None:
                continue
            line = f"{key} = {values[key]}"
        out.append(line)
    return "\n".join(out) + "\n"


def write_dummy(path, **over) -> Path:
    Path(path).write_text(dummy_text(**over))
    return Path(path)


@pytest.fixture(scope="module")
def mesh():
    return lib.Mesh(tomllib.loads(dummy_text())["paths"]["mesh_path"])


def test_example_refused_lists_every_set_me():
    example = HERE / "expb.example.toml"
    out = []
    assert run_expb.check(example, out=out.append) == 1
    text = "\n".join(out)
    keys = lib.set_me_keys(lib.load_settings(example))
    assert len(keys) == 34
    for k in keys:
        assert k in text
    assert "wet cells" in text


def test_dummy_accepted_and_one_set_me_refused(tmp_path):
    out = []
    assert run_expb.check(write_dummy(tmp_path / "ok.toml"), out=out.append) == 0, out
    out = []
    assert run_expb.check(write_dummy(tmp_path / "no.toml", vmax_m_per_s='"SET_ME"'), out=out.append) == 1
    assert "[biology] vmax_m_per_s" in "\n".join(out)


def test_fork_refusals_reach_check(tmp_path):
    out = []
    assert run_expb.check(write_dummy(tmp_path / "bad.toml", length_feeding_mm="1.0"), out=out.append) == 1
    assert "length_feeding_mm" in "\n".join(out)
    with pytest.raises(lib.SettingsError):
        lib.load_settings(write_dummy(tmp_path / "typo.toml") and _append(tmp_path / "typo.toml", "[oops]\n"))


def _append(path, text):
    with open(path, "a") as f:
        f.write(text)
    return path


@pytest.mark.parametrize("method", lib.OFFSHORE_FROM)
def test_prepare_wc_wet_inside_and_seeded(tmp_path, mesh, method):
    settings = write_dummy(tmp_path / "s.toml", offshore_from=f'"{method}"', larvae_per_day="501")
    assert run_expb.prepare(settings, tmp_path / "a", out=lambda m: None) == 0
    assert run_expb.prepare(settings, tmp_path / "b", out=lambda m: None) == 0
    cfg = tomllib.loads((tmp_path / "a" / "run_config.toml").read_text())
    assert (cfg["w_source"], cfg["w_surface"]) == ("continuity", "fixw")
    a, b = np.load(tmp_path / "a" / "release.npz"), np.load(tmp_path / "b" / "release.npz")
    for k in ("lon", "lat", "z", "t_release_s"):
        assert a[k].dtype == np.float64 and np.array_equal(a[k], b[k])
    lon, lat, z, t = a["lon"], a["lat"], a["z"], a["t_release_s"]
    assert lon.size == 501 and np.all(np.diff(t) >= 0) and np.unique(t).tolist() == [43200.0, 64800.0]
    assert np.all((lat >= -18.5) & (lat <= -14.0) & (z >= 0.0) & (z < 50.0))
    d = lib.offshore_distance_m(mesh, lon, lat, method) / 1852.0
    assert np.all((d >= 100.0) & (d <= 150.0))
    j = np.searchsorted(mesh.gphiv[:, 0], lat, side="right")
    i = np.searchsorted(mesh.glamu[0, :], lon, side="right")
    assert np.all(mesh.wet[j, i]) and np.all(z < mesh.H[j, i])
    sc = json.loads((tmp_path / "a" / "scenario.json").read_text())
    assert {"steps", "dt", "biology", "file_times_s", "date_utc"} <= set(sc)
    assert (tmp_path / "a" / "PROVENANCE.json").is_file() and len(sc["file_times_s"]) == 31
    other = write_dummy(tmp_path / "s2.toml", offshore_from=f'"{method}"', larvae_per_day="501", seed="7")
    assert run_expb.prepare(other, tmp_path / "c", out=lambda m: None) == 0
    assert not np.array_equal(np.load(tmp_path / "c" / "release.npz")["lon"], lon)
    with pytest.raises(lib.SettingsError):
        run_expb.prepare(settings, tmp_path / "a", out=lambda m: None)


def test_golden_refused():
    with pytest.raises(lib.SettingsError):
        run_expb.new_folder(Path("/home/danliba/data/golden/p6/expb_must_not_exist"))


def _synthetic(folder, lon_shift=0.0, die=True):
    import pyarrow as pa
    import pyarrow.parquet as pq
    folder.mkdir()
    n = 4
    np.savez(folder / "release.npz", lon=np.full(n, -80.0), lat=np.full(n, -15.0), z=np.full(n, 10.0),
             t_release_s=np.zeros(n))
    t = np.array([0.0, 864000.0])
    stage = np.array([[1, 3], [1, 0 if die else 3], [1, 2], [1, 0]], np.int8)
    cause = np.array([[0, 0], [0, 1 if die else 0], [0, 2], [0, 2]], np.int8)      # larva 2: beached, alive (BS9)
    pid = np.repeat(np.arange(n), 2)
    x = np.tile([-80.0, -79.0 + lon_shift], n)
    pq.write_table(pa.table({"particle_id": pid, "t": np.tile(t, n), "x": x, "y": np.full(2 * n, -15.0),
                             "z": np.tile([10.0, 20.0], n), "bio_stage": stage.ravel(), "bio_cause": cause.ravel(),
                             "bio_age_s": np.tile(t, n), "bio_length_mm": np.tile([1.0, 3.0], n)}),
                   folder / "traj.parquet")
    (folder / "scenario.json").write_text(json.dumps({"date_utc": "2013-10-01T12:00:00", "biology": {
        "daynight_mode": "clock", "sunrise_utc_h": 11.0, "sunset_utc_h": 23.0}}))
    return folder


def test_report_numbers(tmp_path):
    a = report_expb.load_run(_synthetic(tmp_path / "cpu"))
    q = report_expb.quantities(a)
    assert q["cause"] == {"alive": 2, "lethal_temperature": 1, "beached": 1, "left_domain": 0}
    assert q["alive_beached"] == 1
    deaths = run_expb.deaths_from_output(tmp_path / "cpu" / "traj.parquet", 4)
    assert deaths == {"alive": 2, "lethal_temperature": 1, "beached": 1, "left_domain": 0, "alive_of_which_beached": 1,
                      "no_record": 0}
    assert q["stage"] == {"dead": 2, "egg": 0, "yolk_sac": 1, "feeding": 1}
    assert np.allclose(q["distance_km"], lib.great_circle_m(-80.0, -15.0, -79.0, -15.0) / 1000.0)
    assert q["depth"][("day", "feeding")].tolist() == [20.0] and q["depth"][("day", "yolk_sac")].tolist() == [20.0]
    assert report_expb.ks_distance([1, 2], [3, 4]) == 1.0 and report_expb.ks_distance([1, 2], [1, 2]) == 0.0
    assert report_expb.hellinger([0, 0], [1, 1]) == pytest.approx(1.0)
    assert report_expb.hellinger_counts([1, 1], [1, 1]) == 0.0
    b = report_expb.load_run(_synthetic(tmp_path / "gpu", lon_shift=0.001, die=False))
    d = report_expb.position_differences(a, b)
    assert d["n"] == 4 and d["days_after_start"] == 10.0 and d["stage_differs"] == 1 and d["cause_differs"] == 1
    assert d["horizontal_m"]["max"] == pytest.approx(float(lib.great_circle_m(-79.0, -15.0, -78.999, -15.0)))
    assert d["vertical_m"]["max"] == 0.0
    path = report_expb.report([tmp_path / "cpu", tmp_path / "gpu"], tmp_path / "rep")
    assert "Kolmogorov" in path.read_text() and (tmp_path / "rep" / "depth.png").is_file()

# ------------------------------------------------------------------------------- ready settings files (D-308, D-309)

READY = ("run_g1.toml", "run_g2.toml", "run_hatch.toml")
D308_BIOLOGY = {   # the human's numbers (D-307, D-308), copied; G1 growth
    "egg_duration_a": 4.1544, "egg_duration_b_per_degc": 0.038, "egg_duration_c": 0.0715, "egg_duration_d": 1.6558,
    "egg_duration_i": 11, "length_hatch_mm": 2.2, "length_feeding_mm": 3.2, "growth_c1_mm_per_day": -0.598,
    "growth_c2_mm_per_day_per_degc": 0.046, "growth_t_thres_degc": 13.0, "lethal_class_by": "none",
    "lethal_cold_degc": 12.0, "lethal_warm_degc": 24.0, "lethal_exposure_hours": 24.0, "beaching": False,
    "vmax_m_per_s": 0.0, "kz_constant_m2_per_s": 0.0,
}


def test_ready_files_hold_the_given_values():
    s = {name: lib.load_settings(HERE / name) for name in READY}
    for name, x in s.items():
        assert lib.set_me_keys(x) == [], name
        assert "length_init_mm" not in x["biology"]
        assert x["release"] == {"area": "band", "lat_south": -18.5, "lat_north": -14.0, "offshore_min_nm": 100.0,
                                "offshore_max_nm": 150.0, "offshore_from": "nearest_land", "depth_min_m": 0.0,
                                "depth_max_m": 50.0, "larvae_per_day": 40000, "release_days": ["2013-10-01"],
                                "release_hours_utc": [12]}, name
        assert (x["run"]["seed"], x["run"]["lifetime_days"], x["run"]["dt_s"]) == (12345, 31, 1200)
    g1, g2, hatch = (s[name] for name in READY)
    assert {k: g1["biology"][k] for k in D308_BIOLOGY} == D308_BIOLOGY
    assert g2["biology"] == {**g1["biology"], "growth_c1_mm_per_day": 0.23, "growth_c2_mm_per_day_per_degc": 0.0}
    assert hatch["biology"] == g1["biology"]
    assert (g1["run"]["output_interval_h"], g2["run"]["output_interval_h"]) == (6, 6)
    assert hatch["run"]["output_interval_h"] * 3600.0 == 1200.0


@pytest.mark.parametrize("name", READY)
def test_ready_files_pass_check(name):
    """Needs the D-308 keys in the fork (P6-B8n)."""
    out = []
    assert run_expb.check(HERE / name, out=out.append) == 0, out
    assert "40000 larvae" in "\n".join(out) and "--days 30" in "\n".join(out)


def test_prototype_names_its_set_me():
    proto = HERE / "expb_prototype.toml"
    s = lib.load_settings(proto)
    keys = ["[release] release_days", "[release] release_hours_utc", "[run] lifetime_days",
            "[biology] growth_c1_mm_per_day", "[biology] growth_c2_mm_per_day_per_degc"]
    assert lib.set_me_keys(s) == keys and s["release"]["larvae_per_day"] == 20000
    given = {k: v for k, v in D308_BIOLOGY.items() if k not in ("growth_c1_mm_per_day", "growth_c2_mm_per_day_per_degc")}
    assert {k: s["biology"][k] for k in given} == given
    out = []
    assert run_expb.check(proto, out=out.append) == 1
    assert all(k in "\n".join(out) for k in keys)


# ------------------------------------------------------------------------------------------------- G1 / G2 report

GRID = {   # synthetic: 4 x 4 T points, the easternmost column is land
    "X": np.arange(4.0), "Y": np.arange(4.0), "Z": np.array([0.5, 1.5, 3.0]), "faces_x": np.arange(4) + 0.5,
    "faces_y": np.arange(4) + 0.5, "nlev": np.array([[2, 2, 2, 0]] * 4),
}


def test_boundary_cases():
    nan = np.nan
    got = report_g1g2.boundary_cases(GRID, [1.2, 2.2, 1.8, 1.2], [1.2] * 4, [2.0, 2.0, 2.0, 0.2],
                                     np.array([nan, nan, nan, 15.0]))
    assert got["coast"].tolist() == [False, True, False, False]
    assert got["sea_floor"].tolist() == [True, False, True, False]
    assert got["surface"].tolist() == [False, False, False, True]


def _run_folder(folder, times, larvae, interval):
    """larvae: per larva a dict of per-time lists (stage, cause, length) and optional x, z, temp, death_t, age."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    folder.mkdir()
    n, m = len(larvae), len(times)
    np.savez(folder / "release.npz", lon=np.full(n, 1.2), lat=np.full(n, 1.2), z=np.full(n, 2.0), t_release_s=np.zeros(n))

    def column(key, default):
        return np.array([v for a in larvae for v in a.get(key, default)])

    t = np.tile(np.array(times, np.float64), n)
    death_t = np.repeat([a.get("death_t", np.nan) for a in larvae], m)
    age = np.where(np.isnan(death_t), t, np.fmin(t, death_t))
    pq.write_table(pa.table({
        "particle_id": np.repeat(np.arange(n), m), "t": t, "x": column("x", [1.2] * m), "y": np.full(n * m, 1.2),
        "z": column("z", [2.0] * m), "bio_stage": column("stage", [1] * m).astype(np.int8),
        "bio_cause": column("cause", [0] * m).astype(np.int8), "bio_age_s": age,
        "bio_length_mm": column("length", [0.0] * m).astype(np.float64), "bio_death_t": death_t,
        "bio_temperature": column("temp", [15.0] * m).astype(np.float32)}), folder / "traj.parquet")
    (folder / "scenario.json").write_text(json.dumps({"date_utc": "2013-10-01T12:00:00", "dt": 1200.0,
                                                      "output_interval_s": interval, "biology": {"beaching": False}}))
    return folder


def test_g1g2_numbers(tmp_path):
    nan, day = float("nan"), 86400.0
    hatch = _run_folder(tmp_path / "hatch", [0.0, 1200.0, 2400.0, 3600.0], [
        {"stage": [1, 1, 2, 2], "length": [0, 0, 2.2, 2.3]},
        {"stage": [1, 1, 1, 2], "length": [0, 0, 0, 2.2]},
        {"stage": [1, 0, 0, 0], "cause": [0, 1, 1, 1], "death_t": 1200.0},
        {},
        {"cause": [0, 2, 2, 2]},                                                  # beached egg, alive
    ], 1200.0)
    g = _run_folder(tmp_path / "g1", [0.0, 30 * day], [
        {"stage": [1, 3], "length": [0, 4.0], "z": [2.0, 0.2], "temp": [15.0, nan]},   # above Z[0] and no stencil land
        {"stage": [1, 2], "length": [0, 3.0], "cause": [0, 2], "x": [1.2, 2.2], "temp": [15.0, nan]},   # coast
        {"stage": [1, 0], "cause": [0, 1], "death_t": 2 * day, "x": [1.2, 2.2], "temp": [15.0, nan]},   # dead: no case
        {"stage": [1, 0], "length": [0, 2.5], "cause": [0, 2], "death_t": 1.5 * day},
        {"stage": [1, 0], "cause": [0, 3], "death_t": 5 * day},
    ], 21600.0)
    h = report_g1g2.quantities(report_g1g2.load(hatch), GRID)
    assert h["egg_hours"].tolist() == [pytest.approx(2400 / 3600), 1.0]
    assert h["unhatched"] == {"still_egg_alive": 2, "died_as_egg_lethal_temperature": 1, "died_as_egg_beached": 0,
                              "died_as_egg_left_domain": 0, "no_output_record": 0}
    assert h["alive_beached"] == 1
    q = report_g1g2.quantities(report_g1g2.load(g), GRID)
    assert (q["n"], q["dead"], q["alive"], q["alive_beached"], q["beached_alive_ever"]) == (5, 3, 2, 1, 1)
    assert q["cause"] == {"lethal_temperature": 1, "beached": 1, "left_domain": 1}
    assert q["death_age_days"].tolist() == [2.0, 1.5, 5.0]
    assert q["final_length_mm"].tolist() == [4.0, 3.0] and q["final_day"] == 30.0
    assert q["final_stage"] == {"egg": 0, "yolk_sac": 1, "feeding": 1}
    assert q["cases"] == {"coast": 1, "surface": 1, "sea_floor": 1}
    assert q["t_range"] is None and h["t_range"] == [15.0, 15.0]      # g: no living row after release has a T
    text = report_g1g2.report(g, g, hatch, tmp_path / "rep", grid=GRID).read_text()
    assert text.startswith("# PROVISIONAL")
    assert "| min (h) | 0.667 |" in text and "| max (h) | 1.000 |" in text
    assert "| dead: lethal_temperature | 1 (20.000 %) | 1 (20.000 %) |" in text
    for name in ("egg_duration.png", "deaths.png", "length_day30.png"):
        assert (tmp_path / "rep" / name).is_file()


# ------------------------------------------------------------------------------- prototype settings and report (D-316)

PROTO_DAYS = [f"2013-10-{d:02d}" for d in range(1, 12)]


def test_proto_settings_files():
    g1, g2 = (lib.load_settings(HERE / f"run_proto_{g}.toml") for g in ("g1", "g2"))
    base = lib.load_settings(HERE / "expb_prototype.toml")
    for s in (g1, g2):
        assert lib.set_me_keys(s) == []
        assert s["paths"] == base["paths"]
        assert s["release"] == {**base["release"], "release_days": PROTO_DAYS, "release_hours_utc": [12]}
        assert s["release"]["larvae_per_day"] == 20000
        assert s["run"] == {**base["run"], "lifetime_days": 20.01}
        assert (s["run"]["seed"], s["run"]["dt_s"], s["run"]["output_interval_h"]) == (12345, 1200, 6)
    assert g1["biology"] == {**base["biology"], "growth_c1_mm_per_day": -0.598, "growth_c2_mm_per_day_per_degc": 0.046}
    assert {k: g1["biology"][k] for k in D308_BIOLOGY} == D308_BIOLOGY
    assert g2["biology"] == {**g1["biology"], "growth_c1_mm_per_day": 0.23, "growth_c2_mm_per_day_per_degc": 0.0}


@pytest.mark.parametrize("name", ("run_proto_g1.toml", "run_proto_g2.toml"))
def test_proto_files_pass_check(name):
    out = []
    assert run_expb.check(HERE / name, out=out.append) == 0, out
    text = "\n".join(out)
    assert "220000 larvae" in text and "--days 30" in text


def test_proto_lifetime_keeps_the_day20_row():
    """The retirement step (BL2, BL4) lies after the step that ends at day 20; with lifetime 20 it would be that step."""
    for lifetime, steps in ((20.0, 1440), (20.01, 1441)):
        assert lib.particle_steps(np.zeros(1), 30 * 86400.0, 1200, lifetime * lib.DAY_S) == steps


def _mesh_4x4():
    """The synthetic GRID as the mesh of the maps and the coast distance."""
    from types import SimpleNamespace
    j, i = np.meshgrid(np.arange(4.0), np.arange(4.0), indexing="ij")
    return SimpleNamespace(glamt=i, gphit=j, glamu=i + 0.5, gphiv=j + 0.5, land=i == 3, _tree=None)


def _proto_folder(folder, change=None):
    """6-hourly rows to 21 days. Larvae: 0 rests; 1 dies of temperature at 2 d; 2 beached alive from 3 d; 3 leaves the
    domain at 5 d; 4 (released one day later) moves east and back. Rows older than 20 d hold values that must not count."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    folder.mkdir()
    n, interval = 5, 21600.0
    t_rel = np.array([0.0, 0.0, 0.0, 0.0, 86400.0])
    np.savez(folder / "release.npz", lon=np.full(n, 1.2), lat=np.full(n, 1.2), z=np.full(n, 2.0), t_release_s=t_rel)
    k = np.arange(85)                                                    # age 0 .. 21 days
    a = {name: [] for name in ("particle_id", "t", "x", "y", "z", "bio_stage", "bio_cause", "bio_length_mm",
                               "bio_temperature")}
    for p in range(n):
        stage, cause = np.full(k.size, 3), np.zeros(k.size, int)
        x, length = np.full(k.size, 1.2), np.full(k.size, 3.0 + p)
        if p == 1:
            stage[8:], cause[8:] = 0, 1
        if p == 2:
            cause[12:] = 2
        if p == 3:
            stage[20:], cause[20:] = 0, 3
        if p == 4:
            x[1:40] = 1.4
        x[81:], stage[81:], cause[81:] = 3.0, 0, 2
        a["particle_id"].append(np.full(k.size, p))
        a["t"].append(t_rel[p] + k * interval)
        for name, v in (("x", x), ("y", np.full(k.size, 1.2)), ("z", np.full(k.size, 2.0)), ("bio_stage", stage),
                        ("bio_cause", cause), ("bio_length_mm", length), ("bio_temperature", np.full(k.size, 15.0))):
            a[name].append(v)
    types = {"particle_id": np.int64, "t": np.float64, "bio_stage": np.int8, "bio_cause": np.int8}
    cols = {name: np.concatenate(v).astype(types.get(name, np.float32)) for name, v in a.items()}
    if change:
        cols = change(cols)
    order = np.lexsort((cols["particle_id"], cols["t"]))                 # by output time, as a run writes
    pq.write_table(pa.table({name: v[order] for name, v in cols.items()}), folder / "traj.parquet", row_group_size=7)
    (folder / "scenario.json").write_text(json.dumps({"date_utc": "2013-10-01T12:00:00", "output_interval_s": interval}))
    (folder / "run.json").write_text(json.dumps({"device": "cpu", "bio_nan_t_steps": 0, "plan": {"total_bytes": 11}}))
    (folder / "gpu_memory.csv").write_text("100\n4321\n200\n")
    return folder


def test_proto_report_numbers(tmp_path):
    a = report_proto.load(_proto_folder(tmp_path / "g1"))
    q = report_proto.quantities(a, GRID, _mesh_4x4())
    assert a["gpu_mib"] == 4321 and a["n_rows"] == 5 * 81                 # ages past 20 days ignored
    assert q["at20"].all()
    assert q["dead"].tolist() == [False, True, False, True, False]
    assert q["cause"].tolist() == [0, 1, 0, 3, 0]
    assert q["beached"].tolist() == [False, False, True, False, False]
    assert q["stage20"].tolist() == [3, 0, 3, 0, 3]
    assert q["living20"].tolist() == [True, False, True, False, True]
    assert q["length20"][q["living20"]].tolist() == [3.0, 5.0, 7.0]
    leg = float(lib.great_circle_m(1.2, 1.2, np.float32(1.4), 1.2)) / 1000.0
    assert q["travel_km"][4] == pytest.approx(2 * leg, rel=1e-5) and q["straight_km"][4] == pytest.approx(0.0, abs=1e-3)
    assert q["coast_km"][0] == pytest.approx(float(lib.great_circle_m(1.2, 1.2, 3.0, 1.0)) / 1000.0, rel=1e-6)
    assert [(d, int(m.sum())) for d, m in report_proto.cohorts(a)] == [("2013-10-01", 4), ("2013-10-02", 1), ("all", 5)]


def test_proto_identity_and_report(tmp_path):
    g1 = _proto_folder(tmp_path / "g1")

    def other_growth_and_late_rows(c):                                   # neither is part of the trajectory check
        c["bio_length_mm"] = c["bio_length_mm"] + 1
        c["x"][(c["particle_id"] == 0) & (c["t"] == 82 * 21600.0)] = 2.0
        return c

    same = report_proto.identity(report_proto.load(g1), report_proto.load(_proto_folder(tmp_path / "s",
                                                                                        other_growth_and_late_rows)))
    assert same["identical"] and same["rows_differ"] == 0 and same["release_equal"]

    def moved(c):                                                        # one bit of one x, and one row less
        m = np.flatnonzero((c["particle_id"] == 2) & (c["t"] == 10 * 21600.0))
        c["x"][m] = np.nextafter(c["x"][m], np.float32(9))
        keep = ~((c["particle_id"] == 0) & (c["t"] == 80 * 21600.0))
        return {k: v[keep] for k, v in c.items()}

    g2 = _proto_folder(tmp_path / "g2", moved)
    d = report_proto.identity(report_proto.load(g1), report_proto.load(g2))
    assert not d["identical"] and (d["only_g1"], d["only_g2"], d["rows_differ"], d["larvae_differ"]) == (1, 0, 1, 1)
    assert d["first_t_s"] == 10 * 21600.0 and 0.0 < d["max_horizontal_m"] < 1.0 and d["max_vertical_m"] == 0.0
    said = []
    text = report_proto.report(g1, g2, tmp_path / "rep", grid=GRID, mesh=_mesh_4x4(), out=said.append).read_text()
    assert "G1 and G2 trajectories DIFFER" in text and "larvae without a row at exactly day 20: G1 0, G2 1" in said
    assert "| 2013-10-01 | 4 | 2 (50.000 %) | 1 (25.000 %) | 1 (25.000 %) | 0 (0.000 %) |" in text
    for name in ("map_ages_G1.png", "map_ages_G2.png", "map_day20_by_release_G1.png", "map_day20_by_release_G2.png"):
        assert (tmp_path / "rep" / name).is_file()
    one = report_proto.report(g1, g1, tmp_path / "rep2", grid=GRID, mesh=_mesh_4x4(), out=said.append).read_text()
    assert "IDENTICAL" in one and (tmp_path / "rep2" / "map_ages_both.png").is_file()


if __name__ == "__main__":
    if sys.argv[1:2] == ["write-dummy"]:
        write_dummy(sys.argv[2], larvae_per_day=sys.argv[3] if len(sys.argv) > 3 else "2000", release_hours_utc="[12]")
        print(f"DUMMY settings written: {sys.argv[2]}")


# ------------------------------------------------------------------- SOFTWARE TEST, arbitrary values (P6-B8s, D-317)

sys.path.insert(0, str(HERE / "softtest"))
import check_softtest as soft  # noqa: E402

SOFT = HERE / "softtest"
DAY = 86400.0
STOP_FILES = (*READY, "run_proto_g1.toml", "run_proto_g2.toml")


@pytest.mark.parametrize("name", STOP_FILES)
def test_stop_config_text_unchanged(name):
    s = lib.load_settings(HERE / name)
    head = {"mesh_path": s["paths"]["mesh_path"], "w_source": "continuity", "w_surface": "fixw", "on_exhausted": "stop",
            "lifetime_s": float(s["run"]["lifetime_days"]) * 86400.0}
    lines = [f"{k} = {lib._toml_value(v)}" for k, v in head.items()]
    lines += ["", "[biology]"] + [f"{k} = {lib._toml_value(v)}" for k, v in lib.biology_table(s).items()]
    assert lib.config_text(s) == "\n".join(lines) + "\n"


def test_soft_settings_files():
    s = {t: lib.load_settings(SOFT / f"{t}.toml") for t in soft.RUNS}
    g1 = lib.load_settings(HERE / "run_proto_g1.toml")
    on = {"passive": (False, False), "swim": (True, False), "mix": (False, True), "both": (True, True)}
    for tag, x in s.items():
        assert (SOFT / f"{tag}.toml").read_text().startswith("# SOFTWARE TEST, arbitrary values")
        swim, mix = on[tag]
        assert x["biology"]["vmax_m_per_s"] == (0.001 if swim else 0.0)
        assert x["biology"]["kz_constant_m2_per_s"] == (1e-4 if mix else 0.0)
        same = {k: v for k, v in x["biology"].items() if k not in ("vmax_m_per_s", "kz_constant_m2_per_s")}
        assert same == {k: v for k, v in s["passive"]["biology"].items()
                        if k not in ("vmax_m_per_s", "kz_constant_m2_per_s")}
        assert x["release"] == {**g1["release"], "larvae_per_day": 40000, "release_days": ["2013-10-01"]}
        assert x["run"] == {**g1["run"], "lifetime_days": 61, "on_exhausted": "cycle"}
        assert {k: v for k, v in x["biology"].items() if k.startswith(("growth", "egg", "lethal", "length"))} == \
            {k: v for k, v in g1["biology"].items() if k.startswith(("growth", "egg", "lethal", "length"))}
    b = s["swim"]["biology"]
    assert (b["day_depth_m"], b["night_depth_m"], b["daynight_mode"], b["sun_zenith_deg"], b["migration_depth_by"],
            b["kz_substep_c_curv"], b["kz_substep_c_jump"], b["kz_substep_max"]) == \
        (30.0, 10.0, "astronomical", 90.833, "fixed", 1.0, 1.0, 10)


def test_cycle_accepted_and_passed_on(tmp_path):
    out = []
    assert run_expb.check(SOFT / "both.toml", out=out.append) == 0, out
    assert any("cycle" in line for line in out)
    s = lib.load_settings(SOFT / "both.toml")
    assert tomllib.loads(lib.config_text(s))["on_exhausted"] == "cycle"
    with pytest.raises(lib.SettingsError):
        lib.on_exhausted({"run": {"on_exhausted": "wrap"}})
    small = tmp_path / "s.toml"
    small.write_text((SOFT / "both.toml").read_text().replace("larvae_per_day = 40000", "larvae_per_day = 50"))
    assert run_expb.prepare(small, tmp_path / "c", days=60, out=lambda m: None) == 0
    sc = json.loads((tmp_path / "c" / "scenario.json").read_text())
    assert sc["on_exhausted"] == "cycle" and sc["steps"] == 60 * 72
    stop = write_dummy(tmp_path / "d.toml", larvae_per_day="50")
    with pytest.raises(lib.SettingsError):
        run_expb.prepare(stop, tmp_path / "e", days=60, out=lambda m: None)
    assert run_expb.prepare(stop, tmp_path / "f", days=20, out=lambda m: None) == 0
    assert "on_exhausted" not in json.loads((tmp_path / "f" / "scenario.json").read_text())
    with pytest.raises(lib.SettingsError):
        run_expb.run(tmp_path / "f", "cpu", 60, out=lambda m: None)


def test_swim1_step_rules():
    def counts(stage, z0, z1, day=True, H=100.0):
        n = len(z0)
        return soft.evaluate_step(np.full(n, stage) if np.isscalar(stage) else stage, z0, z1, np.full(n, day),
                                  np.full(n, H), 30.0, 10.0, 1.2)

    def bad(r):
        return {k: r[k] for k in soft.VIOLATIONS if r[k]}

    assert bad(counts(3, [4.0, 29.5, 30.0, 40.0], [5.0, 30.0, 30.0, 39.0])) == {}
    assert bad(counts(3, [0.0, 10.5], [1.2, 10.0], day=False)) == {}
    assert bad(counts(3, [20.0], [20.0], H=20.0)) == {}                                          # floor above target
    assert bad(counts(3, [20.0], [20.5], H=20.0)) == {"moved_floor_above_target": 1}
    assert bad(counts(1, [20.0], [20.5])) == {"nonfeeding_moved": 1}
    assert bad(counts(2, [20.0], [20.0])) == {}
    assert bad(counts(3, [20.0], [19.5])) == {"wrong_direction": 1}
    assert bad(counts(3, [29.5], [30.5])) == {"past_target": 1}
    assert bad(counts(3, [20.0], [20.0])) == {"not_moving": 1}
    assert bad(counts(3, [20.0], [22.0])) == {"too_fast": 1}
    r = counts(3, [20.0], [22.0])
    assert r["too_fast_rounding_only"] == 0
    z0 = np.random.default_rng(1).uniform(1.0, 20.0, 1000)
    r = counts(3, z0, z0 + 1.2)                              # DV4's own result: the literal bound fails by rounding
    assert r["too_fast"] > 0 and r["too_fast"] == r["too_fast_rounding_only"] and r["max_abs_dz_m"] < 1.2 + 1e-14
    assert counts(0, [20.0], [21.0])["not_living_moved"] == 1 and bad(counts(0, [20.0], [21.0])) == {}


def _soft_mesh():
    from types import SimpleNamespace
    return SimpleNamespace(glamt=np.full((2, 2), -80.0), gphit=np.full((2, 2), -15.0), nlev=np.array([[0, 3], [3, 3]]),
                           zw=np.array([0.0, 10.0, 25.0, 50.0]), e3b=np.full((2, 2), 25.0))


def test_swim1_sun_table_and_independent_sample():
    import datetime
    acc = soft.Swim1(_soft_mesh(), datetime.date(2013, 10, 1), 43200.0, 90.833, 30.0, 10.0, 1.0)
    n = 700
    j, i = np.ones(n, int), np.ones(n, int)
    z = np.full(n, 20.0)
    acc.add(6 * 3600.0, j, i, np.full(n, 3), z, z + 1.0)               # 18:00 UTC at 80 W: day, towards 30 m
    acc.add(18 * 3600.0, j, i, np.full(n, 3), z, z - 1.0)              # 06:00 UTC: night, towards 10 m
    acc.add(40 * DAY + 6 * 3600.0, j, i, np.full(n, 3), z, z + 1.0)    # after the wrap: the clock keeps running
    r = acc.result()
    assert r["violations"] == 0 and r["larva_steps"] == 2100 and r["independent"]["n"] == soft.SAMPLE
    assert 0 < r["independent"]["n_day"] < soft.SAMPLE
    acc.add(6 * 3600.0, j, i, np.full(n, 3), z, z - 1.0)               # wrong way by day
    assert acc.result()["wrong_direction"] == n
    acc.sample[:, 6] = 1 - acc.sample[:, 6]                             # a wrong day flag is seen by the recomputation
    assert acc.independent()["disagreements"] == soft.SAMPLE



def test_mix_check():
    bins = np.repeat(np.arange(10), 4)
    flat = np.repeat(np.arange(10) * 5.0, 4)
    assert soft.pooled_variance(flat, bins) == 0.0
    assert soft.pooled_variance(flat + np.tile([-1.0, 1.0, -1.0, 1.0], 10), bins) == pytest.approx(4.0 / 3.0)
    small, big = {1: (1.0, 5), 5: (2.0, 5)}, {1: (1.5, 5), 5: (2.5, 5)}
    assert soft.mix_check(small, big)[0] == "PASS"
    assert soft.mix_check(small, {1: (1.5, 5), 5: (2.0, 5)})[0] == "FAIL"
    assert soft.mix_check(small, {1: (1.5, 5)})[0] == "NOT EVALUATED"


def _loop_run(jump=1.0, drop=False):
    nk, n = 34 * 4 + 1, 5
    present, stage = np.ones((nk, n), bool), np.full((nk, n), 3, np.int8)
    step = np.full(nk, 1e-3)
    step[0] = 0.0
    step[121] *= jump                                        # the interval (30, 30.25] days
    x = -80.0 + np.cumsum(step)[:, None] * np.ones((1, n))
    if drop:
        present[121, 2] = False
    stage[60:, 4] = 0                                        # a death is no missing row
    present[80:, 4] = False
    stage[80:, 4] = 0
    return {"present": present, "interval": 21600.0,
            "data": {"x": x, "y": np.full((nk, n), -15.0), "z": np.full((nk, n), 10.0), "bio_stage": stage}}


def test_loop_check():
    assert soft.loop_check(soft.displacements(_loop_run()))[0] == "PASS"
    assert soft.loop_check(soft.displacements(_loop_run(jump=3.0)))[0] == "FAIL"
    d = soft.displacements(_loop_run(drop=True))
    assert d["missing"] == 1 and soft.loop_check(d)[0] == "FAIL"


def test_recruit_coast_polygons_and_check(tmp_path):
    lon, lat = np.arange(-80.0, -77.9, 0.1), np.arange(-17.0, -14.9, 0.1)
    glamu, gphiv = np.meshgrid(lon, lat)
    land = np.zeros(glamu.shape, bool)
    land[:, 15:] = True                                      # coast: the meridian glamu[:, 14]
    polys = soft.coast_polygons(glamu, gphiv, land, -16.0, -15.5, 5.0)
    coast = lon[14]
    d5 = 5.0 * lib.NM_M / soft.M_PER_DEG / np.cos(np.radians(-15.75))
    px = np.array([coast - 0.95 * d5, coast - 1.05 * d5, coast + 0.5 * d5, coast - 0.5 * d5, coast - 0.5 * d5])
    py = np.array([-15.75, -15.75, -15.75, -15.45, -16.05])
    inside = np.zeros(5, bool)
    for p in polys:
        inside |= lib.in_polygon(px, py, np.array(p))
    assert inside.tolist() == [True, False, True, False, False]
    ok = {"released": 10, "recruited": 2}
    four = {t: (ok, (10, 2)) for t in soft.RUNS}
    assert soft.recruit_check(four, 10)[0] == "PASS"
    assert soft.recruit_check({t: ({"released": 10, "recruited": 0}, (10, 0)) for t in soft.RUNS}, 10)[0] == "PASS"
    assert soft.recruit_check(four, 11)[0] == "FAIL"
    assert soft.recruit_check({**four, "mix": (ok, (10, 3))}, 10)[0] == "FAIL"
    text = soft.recruit_settings_text({"c": polys[0]}, {"box": polys[0]}, "2013-10-01T12:00:00", 21600.0)
    (tmp_path / "r.toml").write_text(text)
    import recruitment
    assert recruitment.load_settings(tmp_path / "r.toml")["age_days"] == 40.0


def test_band_polygon_holds_the_release(mesh):
    s = lib.load_settings(SOFT / "passive.toml")
    a = lib.release_area(s)
    lon, lat, _ = lib.draw_positions(mesh, a, 4000, 12345)
    assert lib.in_polygon(lon, lat, np.array(soft.band_polygon(mesh, a))).all()
