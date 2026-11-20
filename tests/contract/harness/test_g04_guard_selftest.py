"""G0.4 (automated part): guard.py --selftest passes."""
import re
import sys

from p0lib import REPO, run


def test_guard_selftest_passes():
    p = run([sys.executable, "-I", REPO / "orchestra" / "bin" / "guard.py", "--selftest"], REPO)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-1000:]
    m = re.search(r"(\d+)/(\d+) cases passed", p.stdout)
    assert m, p.stdout[-500:]
    assert m.group(1) == m.group(2)
    assert int(m.group(2)) >= 48            # ORCHESTRA.md section 9: "runs 48 cases"
    assert "FAIL" not in p.stdout
