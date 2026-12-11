# P5-B3c — numerics-engineer (opus, D-198 / D-203) — PW10: vectorised release-desync warning

**Status.** Spawn only after P5-T4k's P5b tests are committed and frozen (G2.3c is this task's test).
**Goal.** One change per MERGE_SPEC v1.79 PW10 (approved D-202): replace the Python generator in
`_warn_outputdt_release_desync(outputdt, starttime, release_times)` (src/parcels/_core/particleset.py, about l. 528-537,
called once per `ParticleSet.execute`, about l. 451) by one vectorised test with the SAME condition and outcome:
warn iff `outputdt` is truthy and some release time t is finite with remainder(t − starttime, outputdt) != 0, where
(i) the remainder is evaluated only for finite t (no NumPy floating-point warning the old code did not raise);
(ii) the same arithmetic: one subtraction and NumPy's remainder in the dtypes the generator uses;
(iii) the same category (ParticleSetWarning), message text and stacklevel (the caller's line), at most once per call;
(iv) the same outcome for every input the old function accepts (empty, list, float64 / float32 / int arrays, NaN and
±inf, outputdt None / 0 / NaN / inf, starttime NaN, negative differences, −0.0).
Not allowed: when / where it is called, its arguments or text, any other part of `execute` or any other file.
**Files to read.** MERGE_SPEC v1.79 PW10 row (grep "^| PW10"), v1.76 PW3 and PW9 rules, v1.24 K2; tolerances.yaml
P5b.G2.3c entries; tests/contract/kelpstep/test_g23c_release_desync_warning.py (read only: the test you must pass);
src/parcels/_core/particleset.py.
**Files you may write.** src/parcels/_core/particleset.py only (that one function). No tests, bench, contracts.
**Tests that must pass on your branch** (`orchestra/bin/run python tests/check.py suite <s> --task P5-B3c`; suites take
their locks themselves, never lock.py; prefix `ORCHESTRA_LOCK_TIMEOUT=21600` to every suite command, other heavy runs
may hold the machine): kelpstep (incl. P5b G2.3c, all tests), runloop, output, harness (only the known P0 G0.1 timing
test may fail), stream with `--gpu` (all 173 pass, G5.7 included); and the fork's own Parcels unit tests:
`orchestra/bin/run python -m pytest tests/test_particleset.py tests/test_particleset_execute.py tests/test_particlefile.py -q`
(same pass / fail as on main: run it on main's code first in your worktree before the change and report both).
**Attempt budget.** 5 failing runs with the same signature. **Dependencies.** main after P5-T4k's commit (PW5 merged
c24cfb8c; gates P5 PASS at 14635059). **Out of scope.** the built-in lifetime, PW9 and every other PW change,
measurement (P5-P2 does the BC13 pair and the D-196 coastal identity check after you, D-206).
**Rules.** One command per Bash call (no &&, ;, pipes, heredocs); files with Write / Edit only; Python via
orchestra/bin/run; never kill; a refused command: stop and report. Commit on your branch, no co-author trailers.
**Report.** Final message = section 8 report (branch, commit, the change and why each of (i)-(iv) holds, G2.3c speed
ratio, suite results with results files, unit-test before / after); saved as orchestra/reports/P5-B3c-numerics-engineer.md.
