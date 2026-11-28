# P3-T1h text pass: slot_stability, T = 0 pair, OPEN-48 — architect (opus, high)
Brief: briefs/P3-T1h-architect-text-pass.md · Worktree branch: none (main checkout) · Commits: conductor commit
Cost: 185,417 tokens, 68 tool uses, 403 s.
## Result
PASS. Items 1 and 2 are clarifications (D-090, approved by the conductor under D-054). Item 3 is written as OPEN-48 for the human.
## What changed
- MERGE_SPEC.md: status line and change log; v1.40 header; SC2 (1)/(2) and SC4 (1) get a T = 0 clause. At T = 0 every pair is
  (4, 0) by SC1/O3, and at T > 0 the rows are unchanged.
- tolerances.yaml: P3.G3.1 slot_stability quantity per D-088; edge_counts_execute and analytic_interior quantities get the T = 0
  clause.
- DECISIONS: D-090, OPEN-48.
## Conductor checks
- Both YAMLs parse, and all non-text content is identical to 499677fc.
- src/ is untouched, and the tests already match D-090.
## OPEN-48 (for the human)
- All five parallel=True sites are verbatim KELP copies with per-index writes and no float reduction across iterations.
- G2.1 stayed bit-identical with the default thread pool.
- Options:
  - (a) Follow AU1: single-threaded; the cost is unmeasured, up to about 6x on the per-particle part.
  - (b) Amend AU1 to M5's rule.
  - (c1) (b) plus an allow-list of the five functions.
  - (c2) A per_step bitwise check at NUMBA_NUM_THREADS = 1 vs the default.
- Recommendation: (c1) + (c2).
