# P3-T1i — architect — AU1 amendment (OPEN-48 decided: D-091, (c1) + (c2))

Goal: write the human's OPEN-48 decision (D-091) into the contract. This is an approved contract change (D-048).
1. MERGE_SPEC v1.41 AU1 (:1772): replace "and no `parallel=True` (M5)" with M5's rule plus the allow-list (c1):
   parallel=True only on the five functions named in OPEN-48 / D-091; in each, the scan reports (i) an accumulator across
   prange iterations (name assigned before the loop, updated in the body by an augmented assignment or `x = x op ...`),
   (ii) a NumPy reduction or scan call in the body (sum, prod, mean, cumsum, cumprod, dot, ...), (iii) float atomics;
   any parallel=True outside the allow-list is reported. Self-test: a planted accumulator in a scratch copy of one listed
   function is reported, and a planted parallel=True on a function outside the list is reported.
2. (c2): add the thread-count check: P2.G2.1 per_step on a subset (state the subset, e.g. the first N states of the F-S
   fixture, small enough to run in seconds) is bitwise equal when run at NUMBA_NUM_THREADS = 1 and at the default thread
   count, in separate processes. Choose: a new quantity under P3a.G2.1a or an item (3) of cpu_math_mode. Name the test file
   (kelpstep suite) in the AU1 row and the gate map (:1885).
3. tolerances.yaml P3a.G2.1a cpu_math_mode quantity text (around :2022) to match; abs 0, rel 0, metric exact, horizon static
   unchanged. If (c2) is a new quantity, add it with abs 0, rel 0, metric exact.
4. Change log entry (next v1.xx) and the "v1.41 AU1 is not changed (OPEN-48 ...)" line (:232) updated to point at D-091.
Files to read: DECISIONS OPEN-48, D-091; MERGE_SPEC v1.17 M1-M5, v1.41 AU1, v1.44 gate map; tolerances.yaml P3a.G2.1a;
tests/contract/kelpstep/test_g21a_math_mode.py (read only); src/parcels/gpu/step/_cgrid.py, _search.py (read only).
Files you may write: orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml, orchestra/DECISIONS.md
(a note under D-091 with the version written and the quantity choice).
Tests that must pass: tolerances.yaml and gates.yaml parse. Attempt budget: one session. Dependencies: b3377a8e + D-091.
Out of scope: tests, src/, stubs, any other number or gate.
Report: final message (conductor saves orchestra/reports/P3-T1i-architect.md): the exact new AU1 text, the (c2) placement,
files changed.
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths.
