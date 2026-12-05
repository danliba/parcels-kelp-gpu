"""Driver tests for bench/case2.py (P5-I3): the kelp build parses, and the worker command lives under the invoking checkout."""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case2  # noqa: E402


def _args(build):
    return argparse.Namespace(build=build, layout="a", n=10, release_file="/x/r.npz", days=1, probe=False, cold_read=False,
                              bc9=True, wall_limit_s=60.0)


def test_loop_seconds_excludes_warmup_setup():
    # probe at 100k: k3 bucket 27.76 s holds the warm-up's setup (26.9 s) and the measured run's (0.86 s); execute is 5.36 s
    loop = case2.loop_seconds(5.36, 27.76, 26.9, {})
    assert abs(loop - (5.36 - 0.86)) < 1e-9 and loop > 0
    assert case2.loop_seconds(5.0, 1.0, 0.0, {"a": 0.5}) == 3.5          # no warm-up: the old formula
    assert case2.loop_seconds(5.0, None, None, {}) == 5.0


def test_kelp_build_parses():
    r = subprocess.run([sys.executable, str(HERE / "case2.py"), "run", "--build", "kelp", "--layout", "a", "--n", "10",
                        "--release-file", "r.npz", "--out-dir", "o", "--json-dir", "j", "--help"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "kelp" in case2.BUILDS


def test_kelp_command_uses_oracle_launcher_and_no_gpu_lock():
    cmd = case2.worker_command(_args("kelp"), "/o")
    assert str(case2.REPO / "orchestra" / "bin" / "run-oracle") in cmd
    assert cmd.count("gpu") == 0
    assert "--build" in cmd and cmd[cmd.index("--build") + 1] == "kelp"


def test_worker_command_under_invoking_checkout():
    fake = Path("/somewhere/else/checkout")
    for build in ("gpu", "cpu", "kelp"):
        cmd = case2.worker_command(_args(build), "/o", repo=fake)
        paths = [c for c in cmd if c.startswith("/") and c not in ("/x/r.npz", "/o", sys.executable)]
        assert paths and all(p.startswith(str(fake)) for p in paths), paths
    default = case2.worker_command(_args("cpu"), "/o")
    assert str(case2.REPO / "bench" / "case2.py") in default
    assert str(case2.REPO / "orchestra" / "bin" / "run") in default
