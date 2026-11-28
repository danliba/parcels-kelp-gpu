# P3-B2b — integration-engineer — checkpoint and restart (G3.3)

Goal: implement MERGE_SPEC v1.34 CK1-CK13: `write_checkpoint`, `read_checkpoint`, `resume_from_checkpoint` in
src/parcels/kelp/io/_io.py (replacing P3-B2a's NotImplementedError), the resumed-set path in src/parcels/kelp/run/_run.py
and src/parcels/_core/particleset.py (clock, release queue, high-water mark next_id, slot layout preserved, pdata and
_pos64 restored, the record cache rebuilt by CK8), R30 re-check on resume (CK11 (4)), refusals CK7/CK11, bit-identical
continuation across processes (CK13 cases (i)-(iv), O13).
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.34 (CK1-CK13), v1.33 (SL rows the resume must keep),
v1.35 R30/R31, v1.36 and v1.42 (io interfaces), v1.39 O13, v1.24 K3/K5; tolerances.yaml P3.G3.3; DECISIONS D-086 (Q5 meta
keys, Q9 control split, Q10 record builds), D-088; src/parcels/kelp/io/interfaces.py (KelpCheckpoint docstring), _io.py,
src/parcels/kelp/run/_run.py, src/parcels/_core/particleset.py; tests (read only): tests/contract/runloop/test_g33_*.py,
tests/contract/runloop/scripts/ck13_driver.py, tests/contract/runloop/_rl.py, tests/contract/output/test_g32a_rows.py (O13).
Files you may write: src/parcels/kelp/io/_io.py, src/parcels/kelp/run/_run.py, src/parcels/_core/particleset.py,
src/parcels/_core/particlefile.py (only if O13 needs it). NOT interfaces.py, not src/parcels/gpu/**, not tests.
Contract sections: v1.34 CK1-CK13; v1.39 O13.
Tests that must pass: runloop test_g33_checkpoint_file, test_g33_resume, test_g33_restart_keys, test_g33_continuation
(case (iii) needs R31 from P3-B1, merged before this task), output test_g32a_rows O13 cases; no regression in runloop
G3.1, output G3.2a, kelpstep, conversion. Run only via `orchestra/bin/run python tests/check.py suite <name> --task
P3-B2b --budget 5 [-k expr]`. runloop is heavy (6.4 GB on stubs; continuation spawns driver subprocesses): nothing else
heavy may run; the exclusive machine lock enforces this.
Attempt budget: 5 runs per failure signature.
Dependencies: P3-B1 and P3-B2a merged into main.
Out of scope: GPU restart (Phase 4, CK12), contract changes (stop and report).
Report: final message, ORCHESTRA section 8 template, with branch and commit hashes. Commit on the worktree branch; no
Co-Authored-By trailers (CLAUDE.md). Literal absolute paths.
