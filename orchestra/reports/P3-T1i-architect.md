# P3-T1i AU1 amendment (D-091, OPEN-48 (c1) + (c2)) — architect (opus, high)
Brief: briefs/P3-T1i-architect-au1-d091.md · Worktree branch: none (main checkout) · Commits: conductor commit
Cost: 140,252 tokens, 63 tool uses, 453 s.
## Result
PASS. Contract v1.45 is written.
## What changed
- MERGE_SPEC.md:
  - status line, change log, and the v1.41 header note;
  - AU1 row amended:
    - (1) the scan allows parallel=True only on the five allow-listed functions, and reports accumulators, NumPy
      reductions/scans and atomics in their prange bodies;
    - self-tests: planted fastmath, a planted accumulator, and a planted parallel=True outside the list;
    - (3) the thread-count check;
  - gate map row P3a G2.1a;
  - new section v1.45, PA1-PA4 (allow-list, scan) and TC1-TC4 (thread-count check).
- tolerances.yaml: P3a.G2.1a cpu_math_mode quantity text (numbers unchanged); new quantity P3a.G2.1a thread_count:
  - abs 0, rel 0, exact;
  - F-P start_h000, 10,000 particles, one 1200 s step;
  - two child processes run one after the other, NUMBA_NUM_THREADS=1 vs the default (≥ 2);
  - the test lives in kelpstep/test_g21a_math_mode.py.
- DECISIONS: a note under D-091.
## Conductor checks
- tolerances.yaml parses. The only non-text change is ADDED P3a/G2.1a/thread_count (abs 0, rel 0, exact_expected true).
- gates.yaml is byte-identical, and src/ and tests/ are untouched.
## Interpretations (accepted, D-092)
1. A listed function that loses parallel=True is recorded, not reported. Removing it remains a brief rule (D-091), and a stale list name is reported.
2. An augmented update of a shared pre-loop array element is an accumulator.
3. Every atomic in a listed body is reported.
4. "F-S" in the brief meant F-P (start_h000).
## Out of scope, noticed
The gates.yaml P3a G2.1a `note` text (ignored by check.py) does not mention thread_count. This is cosmetic and goes to the next architect text pass.
