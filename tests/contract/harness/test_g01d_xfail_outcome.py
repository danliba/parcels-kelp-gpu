"""G0.1d xfail_outcome (P5a; MERGE_SPEC v1.77 AC8, P4-AUDIT I7-1; tolerances.yaml P5a.G0.1d). An expected failure is not
a pass: a P gate on a scratch suite holding an `xfail`-marked test that fails (outcome xfail) or a non-strict `xfail`
test that passes (outcome xpass) is FAIL and the output names the outcome ("xfail not allowed in contract suites"); a
skipped test keeps today's rule (the gate is not passed, no xfail message). Plain passing tests still pass. Scratch clone,
scratch results and locks, scratch suites, no data."""
import json

from p0lib import clone_env, run, write_probe

PROBE = '''
import pytest

def test_plain():
    pass

@pytest.mark.xfail(reason="planted expected failure")
def test_xfailed():
    assert False

@pytest.mark.xfail(strict=False, reason="planted non-strict xpass")
def test_xpassed():
    pass

@pytest.mark.skip(reason="planted skip")
def test_skipped():
    pass
'''
BASE = "tests/contract/xfprobe/test_xfprobe.py::"
GATES = "PX:\n" + "".join(
    f"  GX.{g}:\n    kind: P\n    suite: xfprobe\n    gpu: false\n    tests:\n      - {BASE}test_{t}\n"
    for g, t in (("plain", "plain"), ("xfail", "xfailed"), ("xpass", "xpassed"), ("skip", "skipped")))
GATES_ALL = "PX:\n  GX.all:\n    kind: P\n    suite: xfprobe\n    gpu: false\n    tests: all\n"
ALL_PROBE = "import pytest\n\ndef test_ok():\n    pass\n\n@pytest.mark.xfail\ndef test_x():\n    assert False\n"


def bed(make_clone, tmp_path, probe, gates):
    clone = make_clone()
    write_probe(clone, "xfprobe", probe)
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(gates)
    env = clone_env(tmp_path)

    def check(*args):
        return run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", *args], clone, env=env)
    p = check("freeze-ids", "xfprobe")
    assert p.returncode == 0, p.stdout + p.stderr
    return check


def rows(tmp_path):
    gj = json.loads(next((tmp_path / "results").glob("gates-PX-*.json")).read_text())
    return {r["gate"]: r for r in gj["gates"]}


def test_xfail_and_xpass_outcomes_fail_their_p_gate_naming_the_outcome(make_clone, tmp_path):
    check = bed(make_clone, tmp_path, PROBE, GATES)
    p = check("gates", "PX")
    out = p.stdout + p.stderr
    assert p.returncode == 1, out
    # the scratch suite really produced the outcomes the rule is about
    rec = json.loads(next((tmp_path / "results" / "xfprobe").glob("*.json")).read_text())
    outcomes = {t["nodeid"].split("::")[-1]: t["outcome"] for t in rec["tests"]}
    assert outcomes["test_plain"] == "passed", outcomes
    assert outcomes["test_xfailed"] in ("xfail", "xfailed"), outcomes
    assert outcomes["test_xpassed"] in ("xpass", "xpassed"), outcomes
    assert outcomes["test_skipped"] == "skipped", outcomes
    r = rows(tmp_path)
    assert r["GX.plain"]["result"] == "PASS", r["GX.plain"]
    for gid, test, word in (("GX.xfail", "test_xfailed", "xfail"), ("GX.xpass", "test_xpassed", "xpass")):
        assert r[gid]["result"] == "FAIL", r[gid]
        assert BASE + test in r[gid]["failing"], r[gid]
        line = next(ln for ln in out.splitlines() if ln.startswith(gid))
        assert "FAIL" in line and BASE + test in line, line
        assert "xfail not allowed in contract suites" in line, line
        assert word in line.replace(BASE + test, ""), line                                  # the outcome is named
    # a skipped test keeps today's rule: not a pass, and no xfail message
    assert r["GX.skip"]["result"] == "FAIL", r["GX.skip"]
    line = next(ln for ln in out.splitlines() if ln.startswith("GX.skip"))
    assert "xfail not allowed" not in line, line


def test_one_xfailed_test_fails_a_whole_suite_gate(make_clone, tmp_path):
    """The same rule for a gate that takes the whole suite (`tests: all`)."""
    check = bed(make_clone, tmp_path, ALL_PROBE, GATES_ALL)
    p = check("gates", "PX")
    assert p.returncode == 1, p.stdout + p.stderr
    line = next(ln for ln in p.stdout.splitlines() if ln.startswith("GX.all"))
    assert "FAIL" in line and "xfail not allowed in contract suites" in line, line
