"""Tests for the stock build of bench/case2.py (P5-W2): argument handling, command, launch env, precheck, JSON shape. No oracle run."""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case2  # noqa: E402


def _args(**kw):
    d = dict(build="stock", layout="a", n=10, release_file="/x/r.npz", days=1, probe=False, cold_read=False, bc9=True,
             wall_limit_s=60.0, json_dir="/j", out_dir="/o", jit_cache="default", output_mode=None, tag="", gate_1m_json=None)
    d.update(kw)
    return argparse.Namespace(**d)


def test_stock_build_parses():
    assert "stock" in case2.BUILDS and case2.CONTENDER_ID["stock"] == "parcels_stock"
    r = subprocess.run([sys.executable, str(HERE / "case2.py"), "run", "--build", "stock", "--layout", "a", "--n", "10",
                        "--release-file", "r.npz", "--out-dir", "o", "--json-dir", "j", "--help"], capture_output=True, text=True)
    assert r.returncode == 0


def test_existing_builds_unchanged():
    assert case2.BUILDS[:4] == ("gpu", "cpu", "kelp", "wyatt")
    assert case2.CONTENDER_ID["wyatt"] == "wyatt_gpu" and case2.CONTENDER_ID["kelp"] == "kelp"


def test_stock_command_machine_lock_only_oracle_launcher():
    fake = Path("/somewhere/else/checkout")
    cmd = case2.worker_command(_args(), "/o", repo=fake)
    assert "machine" in cmd and "--exclusive" in cmd and "gpu" not in cmd           # exclusive machine lock, no gpu lock
    assert str(fake / "orchestra" / "bin" / "run-oracle") in cmd
    assert str(fake / "bench" / "case2.py") in cmd
    assert cmd[cmd.index("--build") + 1] == "stock"


def test_stock_launch_env(monkeypatch):
    monkeypatch.setenv("PARCELS_KELP_DEVICE", "cuda")
    monkeypatch.setenv("PARCELS_KELP_CAPACITY", "5")
    monkeypatch.setenv("OMP_NUM_THREADS", "16")
    e = case2._launch_env(_args(), "/o")
    assert not [k for k in e if k.startswith("PARCELS_KELP_")]
    for k in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        assert e[k] == "1"
    assert "ORCHESTRA_GPU_LOCK" not in e or e["ORCHESTRA_GPU_LOCK"] != "held"


def test_stock_rejects_probe_and_cold_read(tmp_path):
    for kw in ({"probe": True}, {"cold_read": True}):
        a = _args(json_dir=str(tmp_path / "j"), out_dir=str(tmp_path / "o"), **kw)
        assert case2.run(a) == 2
    assert not list((tmp_path / "j").glob("*.json"))


def test_stock_precheck():
    p = case2.stock_precheck(1000, ns_per_particle_step=2000.0)
    assert p["rows"] == 94_000 and p["output_bytes"] == 94_000 * 28 and p["particle_steps"] == 1_116_000
    assert abs(p["time_s"] - 1_116_000 * 2000e-9) < 1e-9
    assert case2.stock_precheck(1_000_000)["output_bytes"] == 94 * 28 * 1_000_000
    assert case2.stock_precheck(10)["time_s"] is None


def test_stock_codes_and_not_matched():
    assert case2.STOCK_DELETE_CODE == 60 and case2.STOCK_GRID_SEARCH_CODE == 52
    txt = " ".join(case2.STOCK_NOT_MATCHED)
    assert "R-010" in txt and "R-011" in txt and "R-007" in txt


def test_record_grid_edge_on_real_stock_pset():
    """RecordGridEdge on a real stock ParticleSet (oracle env, subprocess): records id, x, y, z and t (stock's field is `t`)."""
    import json
    import pytest
    launcher = HERE.parent / "orchestra" / "bin" / "run-oracle"
    if not launcher.exists():
        pytest.skip("run-oracle absent")
    r = subprocess.run([str(launcher), "python", str(HERE / "stock_gridedge_check.py")], capture_output=True, text=True)
    if r.returncode == 3 and "no python" in r.stderr:
        pytest.skip("oracle env absent")
    assert r.returncode == 0, r.stderr[-2000:]
    edge = json.loads(r.stdout.strip().splitlines()[-1])
    assert edge == [{"particle_id": 1, "t": 7.0, "x": 1.25, "y": 1.5, "z": 3.0}]


def test_stock_driver_json_shape_error_grid_edge(tmp_path, monkeypatch):
    """The driver with a faked launch: a worker.json with status error_grid_edge becomes the run status; JSON fields present."""
    import json
    import numpy as np
    rel = tmp_path / "r.npz"
    np.savez(rel, lon=np.zeros(1), lat=np.zeros(1), z=np.zeros(1), release_t=np.zeros(1))
    out_dir, jdir = tmp_path / "o", tmp_path / "j"
    out_dir.mkdir()
    worker = {"status": "error_grid_edge", "execute_s": 2.0, "particle_steps_released": 1000, "n_deleted": 0,
              "grid_edge": {"particle_id": 3, "x": -79.7, "y": 7.3, "z": 5.0, "step": 22},
              "output_stats": {"rows": 12}}

    class P:
        def __init__(self, cmd, **kw):
            (out_dir / "worker.json").write_text(json.dumps(worker))

        def wait(self):
            return 0
    monkeypatch.setattr(case2.subprocess, "Popen", P)
    a = _args(release_file=str(rel), out_dir=str(out_dir), json_dir=str(jdir))
    assert case2.run(a) == 1
    d = json.load(open(jdir / "case2_parcels_stock_a_10.json"))
    assert d["status"] == "error_grid_edge" and d["contender"] == "parcels_stock"
    assert d["grid_edge"]["particle_id"] == 3 and d["grid_edge"]["step"] == 22
    for k in ("wall_total_s", "peak_rss_tree_kb", "not_matched_vs_bc1", "particle_steps_released", "n_deleted", "rows",
              "output_row_bytes_precheck", "precheck_layout_a", "ns_per_particle_step_released"):
        assert k in d
    assert d["ns_per_particle_step_released"] is None                  # no rate from an errored run
