# P5-T1o — architect — SK4 robust measurement: an OPEN for the human (D-188)

**Goal.** Add ONE new OPEN row (next free id after OPEN-108) to orchestra/contracts/MERGE_SPEC.md's OPEN table,
status "pending human", plus a change-log line. Nothing else in the contract changes now: SK4's text, the 100 MB
limit (tolerances.yaml P5.G5.4 / R-012), gates and tests stay as they are until the human decides.
- Question: SK4 (v1.73, l. ~3581) judges max over d >= day 3 of RSS(d) − RSS(day 3) <= 100 MB from ONE run. Five g54
  runs gave 61.8, 76.7, 108.6, 72.1, 98.4 MB (results ~/.orchestra-results/stream/ 0000000175 = 72.1 MB alone on a
  quiet machine; 0000000184 = 98.4 MB in gates P5a at cc9d588d; the 108.6 MB run is in gates-P5a-425a16e1b9.json's
  stream evidence 0000000174; 61.8 MB P5-I1b, orchestra/reports/P5-I1b-integration-engineer.md; 76.7 MB dry run,
  STATUS). The human reads this as noise around the limit (D-188). Which robust measurement, without loosening the
  limit?
- Options, each with cost (runtime: one g54 child run ≈ 9-10 min), what a real leak looks like under it (SK4's own
  argument: a leaked 58.2 MB staging pair or one record per wrap), false-pass / false-fail risk, and what changes
  (SK4 text, test, tolerances.yaml entry form):
  (a) median of 3 runs of the same statistic, limit 100 MB;
  (b) growth slope after warm-up: least-squares slope of RSS(d) over d = 3 … 32 (MB/day) with a limit derived from
      the same 100 MB over the run (100 MB / 29 days ≈ 3.4 MB/day), or the slope's fitted rise over the run <= 100 MB;
  (c) a combination: slope rule as the gate, single-run max drift reported;
  (d) keep as is.
  Read the RSS samples the test records (tests/contract/stream/test_g54_looped_run.py, scripts/g54_child.py; read
  only) to say whether the per-day samples needed for (b) already exist in the child's output. If you need the
  per-day numbers of the five runs and they are not in the results JSON, say so (do not run anything).
- Conductor's recommendation (put it in the OPEN's "recommended" column): (b) with the fitted rise over days 3-32 <= 100 MB
  (same limit, a leak of one staging pair or more shows as a sustained rise; transient allocator peaks do not), plus the
  single-run max drift reported, not gated. If your analysis shows (b) is unsound (e.g. too few samples, a step leak
  at one wrap that a slope would dilute), say so in the row and say which option you would recommend instead and why;
  the conductor brings both to the human.

**Files to read.** MERGE_SPEC v1.73 SK3-SK7, R-012, OPEN table tail; tolerances.yaml P5.G5.4; gates.yaml G5.4;
tests/contract/stream/test_g54_looped_run.py and scripts/g54_child.py (read only); DECISIONS D-186, D-188.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md only (the OPEN row and the change-log line).
**Report.** Final message = section 8 report with the OPEN text, saved by the conductor as
orchestra/reports/P5-T1o-architect.md.
