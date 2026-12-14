"""P5X-O1: run tests/contract/runloop/scripts/ck13_driver.py of the gate-P4 worktree UNCHANGED, with the W config of its parity helper
(tests/contract/p2lib.PARITY) set to w_surface = "fixw" in this process (MERGE_SPEC v1.81 TF14). Usage: p5x_ck13_driver_fixw.py <driver.py> <driver args...>"""
import runpy
import sys
from pathlib import Path

drv = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(drv.parents[1]))      # tests/contract/runloop (_rl)
sys.path.insert(0, str(drv.parents[2]))      # tests/contract (p2lib)
import p2lib  # noqa: E402

assert p2lib.PARITY == {"w_source": "continuity", "w_surface": "residual"}, p2lib.PARITY
p2lib.PARITY["w_surface"] = "fixw"
sys.argv = [str(drv)] + sys.argv[2:]
runpy.run_path(str(drv), run_name="__main__")
