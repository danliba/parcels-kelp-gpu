# P4-T3 — test-engineer (sonnet, medium) — Phase 4 harness part: check.py + P4a harness tests (G0.1b, G0.6b, G0.1c)

**Goal.** Extend tests/check.py and write the P4a harness tests exactly as MERGE_SPEC v1.66's "P4-T3" BUILD-split entry
says, then re-freeze. Items:
1. A7-1 record / reject, with canonical and scratch mode (OV1-OV5; done entirely in tests/check.py, human 2026-11-29;
   nothing in orchestra/bin changes). Caveat: the scratch-clone harness tests set ORCHESTRA_FORK_PACKAGE on purpose
   (tests/contract/p0lib.py:28). If any part is impossible inside check.py, stop and report the exact orchestra/bin
   file:line.
2. ORCHESTRA_GPU_LOCK in the child environment under `--gpu` (CX4).
3. `peak_rss_tree_mb` in the results record (v1.56 A9-2 (host)): the process tree's peak beside the existing
   `peak_rss_mb`.
4. `seq` in the results records (OPEN-58 (a), approved D-104) and the evidence order that G0.1c tests.
5. Monotonic timing (D-098 (2), TM1) in check.py. The frozen harness tests G0.1 / G0.6 / G0.6a timing edits are
   FROZEN-TEST CHANGES: list each (file, test id, before/after) in your report, so the conductor can log them in
   DECISIONS.
6. New tests: harness/test_g01b_overrides.py, harness/test_g06b_gpu_lock_env.py, harness/test_g06b_rss_tree.py,
   harness/test_g01c_evidence_order.py, plus the expected ids for the harness suite.
   - Each new test must FAIL or SKIP on the pre-change check.py (stub-failure rule): show that, e.g. by running it
     against `git show HEAD:tests/check.py` in a scratch copy.
   - Then it must pass on the new check.py.
7. Re-freeze tests/MANIFEST.sha256. Done when `check.py gates P4a` passes G0.1b, G0.6b and G0.1c, and the full
   harness suite passes.

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md;
- MERGE_SPEC.md:
  - OV1-OV5 (grep "| OV1 |" .. "| OV5 |", ~:2675-2679);
  - CX4 (~:2449), TM1 (~:2484);
  - v1.56 "A9-2 (host)" (~:2508), OPEN-58 (~:2252);
  - v1.37 MP1-MP5;
  - v1.66 (BUILD split: P4-T3);
- gates.yaml P4a G0.1b (~:764), G0.6b (~:779), G0.1c (~:838), and the suites block;
- tolerances.yaml P4a.G0.1b overrides, P4a.G0.6b gpu_lock_env / rss_tree, P4a.G0.1c evidence_order;
- tests/check.py (511 lines); tests/contract/harness/* (existing tests); tests/contract/conftest.py,
  tests/contract/p0lib.py;
- orchestra/bin/pytest_results.py, orchestra/bin/lock.py (read only).

**Files you may write.** /home/danliba/parcels-gpu/tests/check.py; /home/danliba/parcels-gpu/tests/contract/harness/**
(new files, plus the listed timing edits to frozen G0.1 / G0.6 / G0.6a tests);
/home/danliba/parcels-gpu/tests/contract/expected_ids/harness.json; /home/danliba/parcels-gpu/tests/MANIFEST.sha256
(freeze). Scratch only in your scratch dir.

**Machine (D-107).** Run only the harness suite and scratch suites, all light. Do NOT run kelpstep, runloop, output,
conversion, wfield, data or mesh. An oracle-keeper task (P4-T2) runs heavy F-C builds in parallel under the EXCLUSIVE
machine lock: your check.py runs will print "[lock] waiting for machine" and wait. That is expected. Do not work
around the lock, and do not count a lock wait as a failure. Tests that exercise locks must use their own
ORCHESTRA_LOCKDIR (scratch), as the existing G0.6 tests do.

**Contract sections.** OV1-OV5, CX4, TM1, A9-2 (host), OPEN-58 (a), MP1-MP5, v1.66.
**Tests that must pass.**
- suite harness (all, incl. the new P4a files);
- `orchestra/bin/run python tests/check.py gates P4a`: G0.1b, G0.6b, G0.1c PASS. The other P4a gates are P4-T4's and
  may FAIL or be missing;
- `verify_manifests.py check` OK for the tests scope after the re-freeze. P4-T2 is writing ~/data/golden/p4/ in
  parallel, so golden-scope problems for p4 files may show until it freezes. Report them as such, never freeze
  golden, and do not touch oracle/ or tests/golden/.
**Attempt budget.** 5 failing runs per signature.
**Dependencies.** main at bd186d41 (contract 24951c37). **Out of scope.** gpu suite, kelpstep / runloop P4a files
(P4-T4), the OUTPUT_METADATA_KEYS change (P4-T4), src/, orchestra/bin/, contract changes (report questions).

**Report.** Final message (ORCHESTRA section 8 template; the conductor saves orchestra/reports/P4-T3-test-engineer.md):
- check.py changes by function;
- the new tests with their stub-failure evidence;
- the frozen-test changes (file, test id, before/after);
- suite results file;
- the `gates P4a` output;
- the frozen file count.
