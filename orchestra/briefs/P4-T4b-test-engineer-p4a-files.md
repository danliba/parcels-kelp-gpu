# P4-T4b — test-engineer (sonnet, medium) — P4a kelpstep / runloop tests and the logged frozen-test changes

**Goal.** Part 1 of 3 of P4-T4 (v1.66 BUILD split). T4c and T4d (the gpu suite) follow; this part does NOT touch
tests/contract/gpu/. Write, as MERGE_SPEC v1.66's gate table and the cited rows specify:
1. kelpstep/test_g21b_parallel_allowlist.py (P4a G2.1b; v1.45 PA1 (D-101), PA5). This is the D-101 TEST CHANGE: a new
   file, test_g21a unchanged. Removing parallel=True from an allow-listed function must also fail (D-092 / D-101).
2. kelpstep/test_g23b_mixed_paths.py (MX1) and kelpstep/test_g23b_no_cuda_import.py (CX1, CX2, DM1, DM5, DM6). Add
   the DM7 shim test here (P4-T1e issue 3; the v1.66 gate map lists G2.3b for CX1 / CX2 / DM6, and DM7 amends DM6).
   - In a fresh subprocess with `numpy.row_stack` deleted first, `import parcels.gpu.cuda` sets it to numpy.vstack
     and leaves "numba.cuda" out of sys.modules.
   - It is idempotent (a sentinel row_stack is kept).
   - Note in your report that this placement needs the conductor's gate-map confirmation (P4-T4 checkpoint).
3. runloop/test_g31a_host_bookkeeping.py (SB1-SB3) and runloop/test_g33a_resume_checks.py (CK11 (1b); OPEN-57 (a)).
4. Frozen-test changes, logged (list each: file, test id, before/after):
   - runloop/test_g33_continuation.py: the RD6 replacement (A3-1);
   - tests/contract/output/_out.py:44-45: the test copy of OUTPUT_METADATA_KEYS gains "kelp_device" at the end, to
     match the stub after P4-T4a (OPEN-67 (a), D-108 (1)). test_g32a_schema.py:212 then passes again. Adjust only what
     the 10 -> 11 key change forces in the G3.2a / O11 tests; the CPU-build expectation is "cpu".
5. tests/check.py freeze-ids: for a gpu: true suite, take the gpu lock (`held("gpu")`) around the collect-only child,
   and set ORCHESTRA_GPU_LOCK=held only inside it (D-114 (3); replaces P4-T3's unlocked setting).
6. Expected ids for kelpstep and runloop (tests/contract/expected_ids/).
7. Stub failures: `check.py stub-failures` (or the existing mechanism) for kelpstep and runloop shows that every new
   test FAILs or SKIPs on the current stubs / main, with no "other" category. Then re-freeze tests/MANIFEST.sha256.
   - A new test that already PASSES on main must be explained in your report: it tests merged Phase 2/3 code, e.g.
     DM7 against the merged shim. The conductor decides.

**Machine (D-107, D-114 (4)).**
- kelpstep, runloop and output are HEAVY (~8.2-8.5 GB; runloop ~28 min). Run them only through check.py (exclusive
  lock), one at a time, and at most twice each in this task. output is needed because of the _out.py key change.
- Iterate on single new files with `orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`, under
  `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G`, one at a time.
- Do NOT run `check.py gates` (it re-runs heavy suites). The conductor runs gates.
- Scheduling rule (human, 2026-11-29): while any heavy run is waiting for the machine lock ("[lock] waiting for
  machine" from your own or another process), do not start new light suites or pytest runs. Wait until the heavy run
  has started. flock has no fairness, so new shared holders would starve it.

**Files to read.**
- orchestra/briefs/_common.md; DECISIONS D-092, D-101, D-104, D-108, D-110, D-114, D-115 and any P4-T4a entry;
- orchestra/reports/P4-T4a-architect.md (when saved), orchestra/reports/P4-T3-test-engineer.md;
- MERGE_SPEC.md:
  - v1.45 PA1-PA5; MX1; CX1, CX2;
  - DM1, DM5, DM6, DM7;
  - SB1-SB3; CK11 (1b); RD6;
  - v1.39 O7, O11;
  - v1.66 gate table (P4a rows) and BUILD split;
- gates.yaml P4a G2.1b, G2.3b, G3.1a, G3.3a; tolerances.yaml P4a.*;
- the existing kelpstep / runloop / output tests and p2lib.py; src/**/interfaces.py (public interfaces only, not
  implementations).

**Files you may write.**
- tests/contract/kelpstep/test_g21b_*.py, test_g23b_*.py;
- tests/contract/runloop/test_g31a_*.py, test_g33a_*.py, test_g33_continuation.py (RD6 only);
- tests/contract/output/_out.py (keys only; plus a forced G3.2a / O11 edit, listed);
- tests/check.py (freeze-ids only);
- tests/contract/expected_ids/{kelpstep,runloop}.json, tests/MANIFEST.sha256 (freeze).

**Tests that must pass.**
- Every pre-existing kelpstep / runloop / output test still passes on main;
- the new tests FAIL or SKIP on main except as explained;
- harness still 71/71 (light; run once);
- verify_manifests check OK after the freeze.
**Attempt budget.** 5 failing runs per signature. **Dependencies.** P4-T4a (stub with kelp_device, uncommitted in the
main checkout; keep it). **Out of scope.** tests/contract/gpu/ (T4c / T4d), src/, contracts (report questions).

**Report.** Final message (section 8 template; the conductor saves orchestra/reports/P4-T4b-test-engineer.md):
- new files and test ids;
- stub-failure table per new test;
- the frozen-test changes (file, id, before/after);
- suite results files;
- frozen file count.
