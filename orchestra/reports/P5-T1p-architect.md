# P5-T1p SK4 = OPEN-109 (e) — architect — DONE
Brief: briefs/P5-T1p-architect-sk4-e.md · Cost: 118,344 tokens, 54 tool uses, 365 s (from the agent's returned usage)
- MERGE_SPEC v1.73 SK4 rewritten (B = median RSS(10..12), middle integer; max over d = 10..32 of RSS(d) − B <= 100 MB;
  29·s <= 100 MB, s = Σ(d − 21)(RSS(d) − R̄)/1012 over d = 10..32, float64; one-sided; a missing day 10..32 fails;
  reported: 33-day list, B, max part, s, 29·s, day-3 max drift, RSS(3); fact (3) corrected; "baseline days move, not
  the limit" note; frozen test gates until the test change merges; soak reading not decided by D-190). SK7, the
  P5.G5.4 tolerance-proposal row, OPEN-109 resolution (decided (e), D-190), change log.
- tolerances.yaml P5.G5.4 host_rss_drift: quantity, reference, horizon (day 10 -> 32, 23 samples), metric, reason; abs
  100,000,000 B and rel 0 unchanged. gates.yaml P5 G5.4 note. Both parse (conductor, scratch parse.py, read-only).
- Unchanged (checked): CV11, OPEN-90, v1.78 G5.4 test-map row. RISKS R-012 not writable by the architect.
- Open points: (1) SK8's soak flag "any SK3-SK5 violation" over 100 days (ramp to about day 29): SK4's soak reading is
  not decided by D-190 -> human. (2) D-189's v1.78 ordering text not written (not in brief) -> next contract pass.
  (3) tests manifest mismatch on the 3 files until the test-engineer's re-freeze.
- Test-engineer work for later (after the cold-read pair, before G5.8): _looplib rss_drift(base=), rss_baseline,
  rss_slope, rss_missing_days; test_g54_looped_run.py docstring, planted cases (7), SK4 test assertions + full 33-day
  failure message + record_property rss_by_day_bytes, rss_baseline_bytes, max_rss_drift_from_baseline_bytes,
  rss_slope_bytes_per_day, rss_fitted_rise_bytes; optional rename (expected_ids/stream.json); re-freeze incl. contracts.
