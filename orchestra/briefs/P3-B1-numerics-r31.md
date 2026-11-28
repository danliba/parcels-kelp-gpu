# P3-B1 — numerics-engineer — R31 non-finite start positions in the CPU step

Goal: implement MERGE_SPEC v1.35 R31 (OPEN-31 decided: a particle with a non-finite start lon/lat/z becomes OUTSIDE
with the codes v1.35 states ((3, 1)); no exception; other particles unaffected): a finiteness mask before the element
search in src/parcels/gpu/step/_cpu.py (and src/parcels/gpu/step/_search.py if the search entry needs it), keeping
G2.1 bit-identity for finite particles. Also make sure v1.41 AU1 (CPU math mode static check) and AU5 (step pins)
hold for the step modules.
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.35 (:1552-1567), v1.41 AU1, AU5 (:1699-1717), v1.17 math
mode (grep "### v1.17"), v1.12 status mapping, v1.44 rows for test_g32b_nonfinite, test_g22a_step_pins,
test_g21a_math_mode; src/parcels/gpu/step/interfaces.py (R31 docstring), _cpu.py, _search.py, _cgrid.py;
tests/contract/output/test_g32b_nonfinite.py, tests/contract/kelpstep/test_g22a_step_pins.py, test_g21a_math_mode.py
(read only); KELP reference E/kelp/numerics/ (read only).
Files you may write: src/parcels/gpu/step/_cpu.py, src/parcels/gpu/step/_search.py, src/parcels/gpu/step/_cgrid.py
(only if needed). NOT interfaces.py, not src/parcels/kelp/**, not tests.
Contract sections: v1.35 R31; v1.41 AU1, AU5; v1.17.
Tests that must pass: kelpstep suite (all, incl. test_g21_per_step / test_g21_trajectory bit-identity and the new
test_g22a_step_pins, test_g21a_math_mode), and in the output suite the function part of test_g32b_nonfinite
(`check.py suite output -k nonfinite` while iterating; the run-path part of that file belongs to P3-B2a and may fail).
Run suites only through `orchestra/bin/run python tests/check.py suite <name> --task P3-B1 --budget 8` (heavy suites
take the exclusive machine lock; another engineer runs in parallel: wait, never bypass).
Attempt budget: 8 runs per failure signature.
Dependencies: step 3 commit (frozen P3 tests).
Out of scope: run path, output, checkpoint (P3-B2a/b); contract changes (stop and report).
HOLD (OPEN-48, human): do NOT remove or add `parallel=True` anywhere. kelpstep test_g21a_math_mode's parallel=True scan
(AU1) is expected to fail until the human decides OPEN-48; that one failure is not this task's. Every other test listed
above must pass.
Report: final message, ORCHESTRA section 8 task report template. Commit on your worktree branch; no Co-Authored-By
trailers (CLAUDE.md). Literal absolute paths.
