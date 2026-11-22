# P3-T2 — test-engineer — check.py evidence rules and heavy-suite lock (first Phase 3 task)
Goal: implement contract v1.37 MP1-MP4, MP6 (heavy suites take the exclusive machine lock; peak_rss_mb and heavy
recorded) and E1-E6 (audit A6-1, A6-3, A9-1: reject_reason applied to fresh runs, one run per suite per `gates`
invocation, incomplete / killed runs rejected, evidence file and exitstatus per row, `check.py stub-failures` with
classes stub / assert / code / other); write tests/contract/harness/test_g01a_evidence.py and
test_g06a_heavy_lock.py; add their ids to expected_ids/harness.json; re-freeze. Done when
`orchestra/bin/run python tests/check.py gates P3a` gives PASS for G0.1a and G0.6a (the other P3a gates are allowed
to fail or be missing now: their tests come in P3-T4).
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.37 (:1588-1630) and v1.44 (:1783-1860); gates.yaml
header, `suites` table and P3a; tolerances.yaml P3a; tests/check.py; tests/contract/conftest.py;
tests/contract/harness/ (existing G0.1, G0.6 tests: test_g06_locks.py); orchestra/bin/lock.py (read only);
orchestra/reports/P2-AUDIT.md A6-1, A6-3, A9-1; DECISIONS D-066 (5), D-073.
Files you may write: tests/check.py, tests/contract/conftest.py, tests/contract/harness/**,
tests/contract/expected_ids/harness.json, tests/MANIFEST.sha256 (freeze), ~/.orchestra-results/.
Contract sections: v1.37 MP1-MP6, E1-E6; v1.44 gate map rows P3a G0.1a, G0.6a.
Tests that must pass: harness suite (all, incl. the new files) and `check.py gates P0` still PASS for G0.1/G0.6
(no regression of the existing harness gates); `check.py gates P3a` G0.1a, G0.6a PASS. Do not run heavy suites
yourself except through check.py (which now takes the exclusive lock); the oracle-keeper may hold the machine lock
for fixture runs in parallel, so wait on the lock, never bypass it.
Attempt budget: 3 runs of the harness suite with distinct failures before you stop and report.
Dependencies: contract approved (D-073), tests manifest re-frozen (P3-T1d), commit at the start of this task.
Out of scope: runloop / output suites and the other P3a test files (P3-T4); src/; contract changes (report any
ambiguity as a question; do not decide it).
Report: final message (conductor saves orchestra/reports/P3-T2-test-engineer.md): what changed in check.py (by rule
id), test ids added, harness results, gates P0 and P3a output, the freeze, open questions.
