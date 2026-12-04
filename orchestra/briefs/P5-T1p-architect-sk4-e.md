# P5-T1p — architect — write OPEN-109 (e) into the contract (D-190)

**Goal.** Write the human's decision D-190 (OPEN-109 option (e)) into the contract, text only, limit unchanged:
- v1.73 SK4: reference B = median of RSS(10), RSS(11), RSS(12) (steady population after the SK7 ramp); gate BOTH
  max over d >= 10 of RSS(d) − B <= 100 MB AND 29·s <= 100 MB, s = least-squares slope of RSS(d) on d over
  d = 10 … 32 (23 samples); report the per-day RSS list (all 33 day boundaries), today's day-3 max drift and s; the
  test records the per-day list (record_property). Correct fact (3): 100 MB is above one u + v staging pair (58.2 MB):
  one leaked record per wrap passes, a leaked pair (116.4 MB) fails the max part. Keep the old text as "was" with a
  dated note (2026-12-04, P5-T1p, reason D-190). "If later runs show the ramp ending after day 10, the baseline days
  move, not the limit" goes in as a note (any move is a contract change for the human).
- tolerances.yaml P5.G5.4 host_rss_drift: reference, horizon (day 10 → day 32), metric (both rules) and reason; abs
  100 MB and rel 0 UNCHANGED. gates.yaml P5 G5.4 note (text). R-012 if it cites the old rule. OPEN-109 row: "decided
  (e), approved 2026-12-04, human (D-190)" (was "pending human"). A change-log line. CV11 / any other row naming
  "after day 3" for host RSS: update consistently, list each place in the report.
- Name in the report exactly what the test-engineer must change later (file, function, assertion, record_property
  names) — the test change runs after P5-P1's cold-read pair (D-189), not now.
**Files to read.** MERGE_SPEC v1.73 SK3-SK9, OPEN-109 row, RISKS R-012, CV11; tolerances.yaml P5.G5.4; gates.yaml P5
G5.4; tests/contract/stream/test_g54_looped_run.py, tests/contract/stream/scripts/g54_child.py, the stream _looplib
(read only); DECISIONS D-188, D-189, D-190; orchestra/reports/P5-T1o-architect.md.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml,
orchestra/contracts/gates.yaml. YAML must stay parseable.
**Tests.** None run (text only). The tests manifest will mismatch on these files until the test-engineer's re-freeze.
**Attempt budget.** 1. **Dependencies.** a713e14e (OPEN-109), af83116b. **Out of scope.** any number, tolerance abs/rel,
gate kind, test file, src/; other OPENs. **Report.** Final message = section 8 report; saved by the conductor as
orchestra/reports/P5-T1p-architect.md.
