# P5-T4h — test-engineer — SK4 test change to OPEN-109 (e) + re-freeze (D-190; after the cold-read pair, D-189)

**Goal.** Change the G5.4 SK4 test to the contract text written by P5-T1p (v1.73 SK4 as now in MERGE_SPEC; tolerances.yaml
P5.G5.4 host_rss_drift; gates.yaml P5 G5.4 note). Limit unchanged (abs 100,000,000 B, rel 0). Exactly the list in
orchestra/reports/P5-T1p-architect.md section "Test-engineer work for later" (from the architect's report):
- tests/contract/stream/_looplib.py: `rss_drift(samples, d0=3, base=None)` (with base: RSS(d) − base for d >= d0;
  without: as today); `rss_baseline(samples, days=(10, 11, 12)) -> int | None` (middle value; None if any missing);
  `rss_slope(samples, d_from=10, d_to=32) -> float | None` (SK4's formula, float64, bytes/day); `rss_missing_days`.
- tests/contract/stream/test_g54_looped_run.py: module docstring SK4 line; planted cases in
  test_the_checks_report_planted_violations_and_pass_clean_data (100 MB ramp days 3-10 passes; 116.4 MB step at day 30
  fails the max part; 58.2 MB step passes; 4 MB/day from day 10 passes max (84 MB) and fails slope (116 MB); +101 MB
  peak on day 20 fails; +50 MB peak on day 11 leaves B unchanged; missing day 11 fails naming the day); the SK4 test:
  assertions missing-days == [], max(rss_drift(samples, d0=10, base=B)) <= T_RSS["abs"], 29 * rss_slope(...) <=
  T_RSS["abs"]; failure message lists all 33 (day, rss_bytes); record_property kept (max_rss_drift_bytes, rss_day3_bytes)
  and added (rss_by_day_bytes, rss_baseline_bytes, max_rss_drift_from_baseline_bytes, rss_slope_bytes_per_day,
  rss_fitted_rise_bytes). Rename the test as the architect suggests and update tests/contract/expected_ids/stream.json
  with `check.py freeze-ids stream` (count unchanged).
- g54_child.py unchanged. Line 76's tolerance assertion unchanged.
**Then.** Re-freeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests` (covers the three contract files
P5-T1p / P5-T1q changed), `... check` -> "manifests OK"; run the stream suite (`orchestra/bin/run python tests/check.py
suite stream --gpu --task P5-T4h`) on your branch: all pass except the 14 G5.7 F-B skips; report the new SK4 values
(B, max part, 29·s) from record_property.
**Branch.** From main (after the bench integration merge, the conductor names the base in the spawn prompt). tests/ only
(+ expected_ids, tests manifest).
**Read.** MERGE_SPEC v1.73 SK4, SK7; tolerances.yaml P5.G5.4; gates.yaml P5 G5.4; orchestra/reports/P5-T1p-architect.md;
DECISIONS D-188, D-190; the two test files and _looplib.py.
**Attempt budget.** 3. **Out of scope.** any tolerance number, src/, bench/, contracts.
**Rules.** Edits with Write / Edit only; one command per Bash call; Python via orchestra/bin/run; a refused command:
stop and report (the conductor asks the human; known: freeze-ids was refused once for P5-T4c). No co-author trailers.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-T4h-test-engineer.md.
