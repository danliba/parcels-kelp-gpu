# P4-B0 — numerics-engineer (sonnet, high) — NumPy 2.5 compatibility shim in parcels.gpu.cuda (D-110)

**Goal.** Create `src/parcels/gpu/cuda/__init__.py` that applies the shim of MERGE_SPEC's D-110 row (written in
P4-T1e; read it, it is authoritative). The shim, before numba.cuda is imported anywhere in the package:
`if not hasattr(numpy, "row_stack"): numpy.row_stack = numpy.vstack`.
- Comment: numba-cuda 0.30.4 (numba_cuda/numba/cuda/np/arrayobj.py:6860) calls np.row_stack, which NumPy 2.5 removed.
  To be removed when numba-cuda supports NumPy 2.5 (D-110).
- The file imports numpy only. No numba / numba.cuda import, no submodule import (not even .interfaces, unless the
  D-110 row says otherwise), and no CUDA call (CX1, CX2, DM6 as amended).
- Idempotent: it does nothing when numpy has row_stack.
- No other file changes. No interfaces.py edits (branch check fails on them).

**Files to read.** /home/danliba/parcels-gpu/orchestra/briefs/_common.md; MERGE_SPEC.md: the D-110 row (grep "D-110"),
v1.47 DM1 and DM6 (grep "| DM6 |"), v1.53 CX1 and CX2 (grep "| CX1 |", "| CX2 |");
src/parcels/gpu/cuda/interfaces.py (read only, for the package's context);
tests/contract/kelpstep/test_g21a_math_mode.py lines 190-230 (it walks package __init__.py files).

**Files you may write.** src/parcels/gpu/cuda/__init__.py (new) only, in your worktree.

**Checks you run while iterating** (in your worktree, through orchestra/bin/run, task id P4-B0):
1. Fresh interpreter: `orchestra/bin/run python -c "import numpy; import parcels.gpu.cuda, sys; print(numpy.row_stack is numpy.vstack, 'numba.cuda' in sys.modules)"`.
   Expect `True False`.
2. `orchestra/bin/run python tests/check.py suite kelpstep --task P4-B0 --budget 3`. This is heavy (~8.2 GB, ~10 min):
   run it once, alone, in the foreground; nothing else heavy runs on the machine (D-107). Expect 174/174.
Do NOT launch a CUDA kernel or create a context (the conductor's smoke test does that under the gpu lock).

**Contract sections.** D-110 row; DM1, DM6; CX1, CX2.
**Tests that must pass.** Suite kelpstep (all 174). **Attempt budget.** 3 failing runs per signature.
**Dependencies.** P4-T1e/P4-T1f committed to main (the D-110 row). **Out of scope.** Any kernel, any other gpu/ file,
tests/, environment changes. Report anything else you notice.

**Report.** Final message (ORCHESTRA section 8 template), with commit hash and branch name; the conductor saves
orchestra/reports/P4-B0-numerics-engineer.md.
