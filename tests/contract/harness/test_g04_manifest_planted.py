"""G0.4 (automated part): verify_manifests.py catches a planted change and a planted extra file, in a SCRATCH clone
(never in this checkout). Covers the tests scope and the golden scope (scratch ORCHESTRA_GOLDEN)."""
import sys
from pathlib import Path

from p0lib import clone_env, run


def vm(clone, env, *args):
    return run([sys.executable, "-I", clone / "orchestra" / "bin" / "verify_manifests.py", *args], clone, env=env)


def test_tests_scope_planted_change_and_extra_file(make_clone, tmp_path):
    clone = make_clone()
    env = clone_env(tmp_path, ORCHESTRA_GOLDEN=tmp_path / "golden")
    (tmp_path / "golden").mkdir()
    assert vm(clone, env, "freeze", "tests").returncode == 0
    man = clone / "tests" / "MANIFEST.sha256"
    assert man.exists()
    base = vm(clone, env, "check")
    assert "tests: " not in base.stdout, base.stdout

    victim = clone / "tests" / "contract" / "harness" / "test_g04_guard_selftest.py"
    orig = victim.read_text()
    victim.write_text(orig + "\n# planted change\n")
    p = vm(clone, env, "check")
    assert p.returncode == 1 and "changed tests/contract/harness/test_g04_guard_selftest.py" in p.stdout, p.stdout
    victim.write_text(orig)
    assert "tests: " not in vm(clone, env, "check").stdout

    extra = clone / "tests" / "contract" / "harness" / "test_planted_extra.py"
    extra.write_text("def test_x():\n    pass\n")
    p = vm(clone, env, "check")
    assert p.returncode == 1 and "not in manifest tests/contract/harness/test_planted_extra.py" in p.stdout, p.stdout
    extra.unlink()

    tol = clone / "orchestra" / "contracts" / "tolerances.yaml"
    tol.write_text(tol.read_text() + "\n# planted\n")
    p = vm(clone, env, "check")
    assert p.returncode == 1 and "changed orchestra/contracts/tolerances.yaml" in p.stdout, p.stdout

    gone = clone / "tests" / "check.py"
    keep = gone.read_text()
    gone.unlink()
    p = vm(clone, env, "check")
    assert p.returncode == 1 and "missing tests/check.py" in p.stdout, p.stdout
    gone.write_text(keep)


def test_golden_scope_planted_change_and_extra_file(make_clone, tmp_path):
    clone = make_clone()
    gold = tmp_path / "golden"
    (gold / "p0" / "kelp").mkdir(parents=True)
    f = gold / "p0" / "kelp" / "out.txt"
    f.write_text("golden\n")
    env = clone_env(tmp_path, ORCHESTRA_GOLDEN=gold)
    assert vm(clone, env, "freeze", "golden").returncode == 0
    assert "golden: " not in vm(clone, env, "check").stdout
    f.write_text("planted\n")
    p = vm(clone, env, "check")
    assert p.returncode == 1 and "changed p0/kelp/out.txt" in p.stdout, p.stdout
    f.write_text("golden\n")
    (gold / "p0" / "kelp" / "extra.txt").write_text("x")
    p = vm(clone, env, "check")
    assert p.returncode == 1 and "not in manifest p0/kelp/extra.txt" in p.stdout, p.stdout
