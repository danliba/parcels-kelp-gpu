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
import run_expb  # noqa: E402

DUMMY = {   # DUMMY VALUES, TESTS ONLY
    "offshore_from": '"nearest_land"', "release_days": '["2013-10-02"]', "release_hours_utc": "[0, 6]",
    "seed": "12345", "lifetime_days": "20", "output_interval_h": "4",
    "length_init_mm": "1.0", "length_hatch_mm": "1.05", "length_feeding_mm": "1.1",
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
    assert len(keys) == 30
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
    assert run_expb.check(write_dummy(tmp_path / "bad.toml", length_hatch_mm="0.5"), out=out.append) == 1
    assert "length_init_mm" in "\n".join(out)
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
    cause = np.array([[0, 0], [0, 1 if die else 0], [0, 0], [0, 2]], np.int8)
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


if __name__ == "__main__":
    if sys.argv[1:2] == ["write-dummy"]:
        write_dummy(sys.argv[2], larvae_per_day=sys.argv[3] if len(sys.argv) > 3 else "2000", release_hours_utc="[12]")
        print(f"DUMMY settings written: {sys.argv[2]}")
