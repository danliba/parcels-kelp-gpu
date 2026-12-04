"""Tests for the wyatt build of bench/case2.py (P5-W1): parses, command under the invoking checkout, the 2M VRAM gate."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case2  # noqa: E402


def _args(**kw):
    d = dict(build="wyatt", layout="a", n=10, release_file="/x/r.npz", days=1, probe=False, cold_read=False, bc9=True,
             wall_limit_s=60.0, json_dir="/j", out_dir="/o", jit_cache="default", output_mode=None, tag="", gate_1m_json=None)
    d.update(kw)
    return argparse.Namespace(**d)


def test_wyatt_build_parses():
    assert "wyatt" in case2.BUILDS
    r = subprocess.run([sys.executable, str(HERE / "case2.py"), "run", "--build", "wyatt", "--layout", "a", "--n", "10",
                        "--release-file", "r.npz", "--out-dir", "o", "--json-dir", "j", "--help"], capture_output=True, text=True)
    assert r.returncode == 0
    assert case2.CONTENDER_ID["wyatt"] == "wyatt_gpu"


def test_wyatt_command_under_invoking_checkout():
    fake = Path("/somewhere/else/checkout")
    cmd = case2.worker_command(_args(), "/o", repo=fake)
    assert str(fake / "bench" / "case2.py") in cmd
    assert str(fake / "orchestra" / "bin" / "lock.py") in cmd
    assert cmd.index("machine") < cmd.index("gpu")                   # machine lock exclusive, then the gpu lock
    assert case2.WYATT_ENV_PY in cmd
    assert str(fake / "orchestra" / "bin" / "run") not in cmd        # WF3 env's own python, not the repo env
    others = [c for c in cmd if c.startswith("/") and c not in ("/x/r.npz", "/o", sys.executable, case2.WYATT_ENV_PY)]
    assert others and all(p.startswith(str(fake)) for p in others), others
    assert cmd[cmd.index("--build") + 1] == "wyatt"


def test_wyatt_launch_env():
    e = case2._launch_env(_args(), "/o")
    assert e["PYTHONPATH"] == case2.WYATT_SRC and e["ORCHESTRA_GPU_LOCK"] == "held"
    assert "PARCELS_KELP_DEVICE" not in e


def test_2m_gate(tmp_path):
    def write(v):
        p = tmp_path / f"one_m_{v}.json"
        p.write_text(json.dumps({"worker": {"vram": {"max_memory_reserved_bytes": v}}}))
        return str(p)
    assert case2.wyatt_2m_gate(write(4_500_000_000))[0] is True       # <= 4.5 GB passes
    assert case2.wyatt_2m_gate(write(4_500_000_001))[0] is False      # above fails
    assert case2.wyatt_2m_gate(str(tmp_path / "missing.json"))[0] is False


def test_2m_run_refused_without_gate(tmp_path):
    a = _args(n=2_000_000, json_dir=str(tmp_path / "j"), out_dir=str(tmp_path / "o"))
    assert case2.run(a) == 3                                           # refused before any launch
    assert not list((tmp_path / "j").glob("*.json"))
