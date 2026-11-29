# P4-B0 NumPy 2.5 compatibility shim in parcels.gpu.cuda — numerics-engineer (sonnet, high)
Brief: briefs/P4-B0-numerics-numpy-shim.md · Worktree branch: worktree-agent-ad6fac757355945e7 · Commits: fefd972e
Cost: 18,913 tokens, 10 tool uses, 670 s.

## Result
PASS. src/parcels/gpu/cuda/__init__.py holds the DM7 shim; the kelpstep suite passes 174/174.

## What changed
src/parcels/gpu/cuda/__init__.py (new, 13 lines):
- docstring;
- `import numpy` only;
- `if not hasattr(numpy, "row_stack"): numpy.row_stack = numpy.vstack`, with a removal comment (D-110) naming
  numba-cuda 0.30.4 arrayobj.py:6860.
No numba import, no submodule import, no CUDA call (DM7, CX1, CX2). No other file changed.

## Tests
- Import check in a fresh interpreter: `numpy.row_stack is numpy.vstack` True, `'numba.cuda' in sys.modules` False
  (numpy 2.5.4).
- `check.py suite kelpstep --task P4-B0 --budget 3`: 174 passed, 610.5 s.
  - Results file: ~/.orchestra-results/kelpstep/20261129T141022880834Z-24951c3716-worktree-agent-ad6fac757355945e7.json
  - 2 warnings: a NumbaPerformanceWarning (parallel=True probe in test_g21a_math_mode).
- No CUDA kernel or context.

## Attempts
1 run, 0 failures.

## Contract issues
none

## Out of scope, noticed
No test exercises the shim until a kernel compiles: the conductor's GPU smoke test does, and P4-T4's DM7 test will.
