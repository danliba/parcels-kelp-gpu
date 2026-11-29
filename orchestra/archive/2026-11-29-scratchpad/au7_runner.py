"""Runtime mutation (no file is changed): W land markers at frame cells (j == 0 or i == 0) are accepted by read_tsw,
as if the T/S element-cell restriction of AU7 were applied to W as well. Usage: au7_runner.py base|mutant <test args>"""
import re
import sys

sys.dont_write_bytecode = True
import pytest  # noqa: E402

import parcels.kelp.run.interfaces as ri  # noqa: E402

mode = sys.argv[1]
if mode == "mutant":
    orig = ri.read_tsw
    pat = re.compile(r"\(k, j, i\) = \((\d+), (\d+), (\d+)\)")

    def bad(path, variable, record, mesh):
        try:
            return orig(path, variable, record, mesh)
        except ValueError as e:
            m = pat.search(str(e))
            if variable == "vovecrtz" and "land marker" in str(e) and m and (m[2] == "0" or m[3] == "0"):
                return None
            raise

    ri.read_tsw = bad
sys.exit(pytest.main(sys.argv[2:] + ["-p", "no:cacheprovider", "-q"]))
