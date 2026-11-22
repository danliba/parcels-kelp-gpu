"""G2.1 golden_content (tolerances.yaml P2.G2.1 golden_content; MERGE_SPEC v1.28 F-G, audit I2-6). Boolean: file facts.

The p0 KELP golden ~/data/golden/p0/kelp/w10_10k is the run G2.1 assumes. Items of the entry: (1) kelp_traj.nc (10000
particles, float64 lon / lat / z, 60 output times 14400 * n s after 2013-10-01T12:00:00 by value, release_* equal to the
float64 parse of the release-set file named in PROVENANCE.json, bit for bit, in file order); (2) kelp_config.yaml key by key
as oracle/golden_kelp.py writes it (no diffusion, no velocity_float32 key); (3) PROVENANCE.json names oracle/golden_kelp.py
and KELP commit e72e3b76, its input sha256 equal the derived MANIFEST for the mesh and the W10 forcing files; (4) the golden
manifest lists every file of the directory and verifies. The D-020 / D-021 set membership (main 9000 at 300 m, edge_surface
500 at 10 m, edge_bottom 500 at 10 m above the floor) covers the 10000 ids exactly once.

This test needs no fork code: it is a golden check and passes on the stubs (stated in the P2-T3 report).
Item (4) verifies the manifest entries of p0/kelp itself; the whole-tree `verify_manifests.py check` is G0.2's test
(test_g02_golden_manifest.py) and also sees the not yet frozen p2 fixtures.
"""
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

import p0lib
import p2lib
from p0lib import DERIVED, GOLDEN_ROOT, nc, sha256_file

PROV = p2lib.P0_KELP / "PROVENANCE.json"
CONFIG = p2lib.P0_RUN / "kelp_config.yaml"


def _prov():
    p2lib.need(PROV, what="p0 KELP golden PROVENANCE.json")
    return json.loads(PROV.read_text())


def _traj():
    p2lib.need(p2lib.GOLDEN_TRAJ, what="p0 KELP golden kelp_traj.nc")
    return nc(p2lib.GOLDEN_TRAJ)


def test_trajectory_file_layout_and_times(record_property):
    """(1) 10000 particles, lon / lat / z float64, exactly 60 output times equal to 14400 * n s (n = 1..60) by value, the
    time axis counted from 2013-10-01 12:00:00, trajectory ids 0..9999."""
    with _traj() as d:
        assert d.dimensions["trajectory"].size == p2lib.N_PART
        assert d.dimensions["time"].size == 60
        for v in ("lon", "lat", "z", "release_lon", "release_lat", "release_z"):
            assert d[v].dtype == np.float64, f"{v} is {d[v].dtype}, G2.1 needs float64 positions (OPEN-16)"
        t = np.asarray(d["time"][...])
        units = d["time"].getncattr("units").replace("T", " ")
        assert units.startswith("seconds since 2013-10-01 12:00:00"), f"time units {units!r}"
        assert np.array_equal(t, 14400.0 * np.arange(1, 61)), "output times are not 14400 * n s"
        assert np.array_equal(np.asarray(d["trajectory"][...]), np.arange(p2lib.N_PART))
        record_property("n_particles", p2lib.N_PART)
        record_property("n_times", 60)


def test_release_values_equal_release_file_bitwise(record_property):
    """(1) release_lon / lat / z == float64 parse (numpy.loadtxt, comments '#') of the release-set file named in
    PROVENANCE.json (its sha256 recorded there), bit for bit, in file order; the config's inicloud is that file."""
    prov = _prov()
    want = prov["release_set"]["files"]["w10_10k"]["release_set_txt"]
    p2lib.need(p2lib.RELEASE_TXT, what="p0 release_set.txt")
    assert sha256_file(p2lib.RELEASE_TXT) == want, "release_set.txt differs from the sha256 in PROVENANCE.json"
    rel = np.loadtxt(p2lib.RELEASE_TXT, comments="#")
    assert rel.shape == (p2lib.N_PART, 3) and rel.dtype == np.float64
    with _traj() as d:
        for col, name in enumerate(("release_lon", "release_lat", "release_z")):
            got = np.asarray(d[name][...])
            assert np.array_equal(p2lib.bits(got), p2lib.bits(rel[:, col])), f"{name} != release file column {col}"
    cfg = yaml.safe_load(CONFIG.read_text())
    assert Path(cfg["data"]["inicloud"]).name == "release_set.txt"
    record_property("release_sha256", want)


def test_config_equals_golden_kelp_script_config():
    """(2) kelp_config.yaml equals, key by key, the config oracle/golden_kelp.py writes: mode Fdrift2D false, Fdrift3D true,
    time_dir 1.0, track_failure_reason true; numerics dt 1200.0, integrator rk4, uv_interp nemo_cgrid, temporal_interp true,
    output_freq 12; mesh type nemo, nemo_grid cgrid, meshpath = the derived mesh; data ncinput = the W10 crop grid_T file,
    time_averaging instant; time start_time_idx 0, n_steps 720, on_exhausted stop; no diffusion, no velocity_float32."""
    p2lib.need(CONFIG, what="p0 KELP golden kelp_config.yaml")
    cfg = yaml.safe_load(CONFIG.read_text())
    assert set(cfg) == {"mode", "numerics", "mesh", "data", "time"}, sorted(cfg)
    assert cfg["mode"] == {"Fdrift2D": False, "Fdrift3D": True, "time_dir": 1.0, "track_failure_reason": True}
    assert cfg["numerics"] == {"dt": 1200.0, "integrator": "rk4", "uv_interp": "nemo_cgrid", "temporal_interp": True,
                               "output_freq": 12}
    assert cfg["mesh"]["type"] == "nemo" and cfg["mesh"]["nemo_grid"] == "cgrid"
    assert set(cfg["mesh"]) == {"type", "nemo_grid", "meshpath"}
    assert Path(cfg["mesh"]["meshpath"]) == p0lib.MESH_PATHS["peru"]
    assert Path(cfg["data"]["ncinput"]) == p2lib.W10["T"]
    assert cfg["data"]["time_averaging"] == "instant"
    assert set(cfg["data"]) == {"ncinput", "inicloud", "output_path", "time_averaging"}
    assert cfg["time"] == {"start_time_idx": 0, "n_steps": 720, "on_exhausted": "stop"}
    text = CONFIG.read_text().lower()
    assert "diffusion" not in text and "velocity_float32" not in text


def test_provenance_names_script_commit_and_input_hashes():
    """(3) PROVENANCE.json names oracle/golden_kelp.py and KELP commit e72e3b76; its input sha256 equal the derived
    MANIFEST.sha256 for the mesh and the four W10 forcing files (all five must be listed)."""
    prov = _prov()
    assert prov["script"].endswith("oracle/golden_kelp.py"), prov["script"]
    assert any("oracle/golden_kelp.py" in c for c in prov["commands"])
    assert "e72e3b76" in prov["code"]
    man = DERIVED / "MANIFEST.sha256"
    p2lib.need(man, what="derived MANIFEST.sha256")
    listed = {}
    for line in man.read_text().splitlines():
        if line.strip():
            digest, rel = line.split("  ", 1)
            listed[rel] = digest
    by_rel = {}
    for inp in prov["inputs"]:
        p = Path(inp["path"])
        if str(p).startswith(str(DERIVED) + "/"):
            by_rel[str(p.relative_to(DERIVED))] = inp["sha256"]
    required = ["mesh/PSY4V3R1_peru_mesh_mask.nc"] + [str(p.relative_to(DERIVED)) for p in p2lib.W10.values()]
    for rel in required:
        assert rel in by_rel, f"PROVENANCE inputs do not list {rel}"
        assert rel in listed, f"derived MANIFEST does not list {rel}"
        assert by_rel[rel] == listed[rel], f"{rel}: PROVENANCE sha256 differs from the derived MANIFEST"


def test_golden_manifest_lists_and_verifies_every_file_of_p0_kelp(record_property):
    """(4) every file under ~/data/golden/p0/kelp is in tests/golden/MANIFEST.sha256 and its sha256 matches."""
    p2lib.need(p2lib.MAIN_MANIFEST, what="golden manifest (frozen)")
    listed = {}
    for line in p2lib.MAIN_MANIFEST.read_text().splitlines():
        if line.strip():
            digest, rel = line.split("  ", 1)
            listed[rel] = digest
    files = sorted(p for p in p2lib.P0_KELP.rglob("*") if p.is_file())
    assert files, "no files under p0/kelp"
    unlisted = [str(p.relative_to(GOLDEN_ROOT)) for p in files if str(p.relative_to(GOLDEN_ROOT)) not in listed]
    assert not unlisted, f"not in the golden manifest: {unlisted[:5]}"
    bad = [str(p.relative_to(GOLDEN_ROOT)) for p in files if sha256_file(p) != listed[str(p.relative_to(GOLDEN_ROOT))]]
    assert not bad, f"sha256 differs from the golden manifest: {bad[:5]}"
    listed_kelp = [r for r in listed if r.startswith("p0/kelp/")]
    missing = [r for r in listed_kelp if not (GOLDEN_ROOT / r).exists()]
    assert not missing, f"listed but missing: {missing[:5]}"
    record_property("n_files", len(files))


def test_set_membership_covers_the_10000_ids_exactly_once(record_property):
    """The D-020 / D-021 sets: release_set.csv (sha256 in PROVENANCE.json) gives main 9000 at 300 m, edge_surface 500 at
    10 m, edge_bottom 500 at 10 m above the floor; counts as release_points.json; every id once."""
    prov = _prov()
    p2lib.need(p2lib.RELEASE_CSV, p2lib.P0_RUN / "release_points.json", what="p0 release_set.csv / release_points.json")
    assert sha256_file(p2lib.RELEASE_CSV) == prov["release_set"]["files"]["w10_10k"]["release_set_csv"]
    rp = json.loads((p2lib.P0_RUN / "release_points.json").read_text())
    sets = np.array(p2lib.release_sets_by_id())            # also asserts ids 0..N-1 once each, in order
    assert len(sets) == p2lib.N_PART
    counts = {s: int((sets == s).sum()) for s in p2lib.SUBSETS}
    assert counts == {"main": rp["n_main"], "edge_surface": rp["n_edge_surface"], "edge_bottom": rp["n_edge_bottom"]}
    assert counts == {"main": 9000, "edge_surface": 500, "edge_bottom": 500}
    assert sum(counts.values()) == p2lib.N_PART
    rel = p2lib.release_set()
    import csv
    with open(p2lib.RELEASE_CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    depth_col = np.array([float(r["column_depth_m"]) for r in rows])
    z = rel[:, 2]
    assert np.all(z[sets == "main"] == 300.0)
    assert np.all(z[sets == "edge_surface"] == 10.0)
    assert np.allclose(z[sets == "edge_bottom"], depth_col[sets == "edge_bottom"] - 10.0, rtol=0, atol=1e-3)
    record_property("counts", counts)


def test_no_nan_in_alive_particles_and_codes_as_stored(record_property):
    """nan_rule: no NaN in lon, lat, z of an ALIVE particle (status 1); the stored codes are recorded."""
    with _traj() as d:
        status = np.asarray(d["status"][...])
        alive = status == 1
        for v in ("lon", "lat", "z"):
            a = np.asarray(d[v][...])
            assert np.isfinite(a[alive]).all(), f"{v} has non-finite values at ALIVE records"
        fr = np.asarray(d["failure_reason"][...])
    record_property("status_values", {int(k): int(n) for k, n in zip(*np.unique(status, return_counts=True))})
    record_property("failure_reason_values", {int(k): int(n) for k, n in zip(*np.unique(fr, return_counts=True))})
