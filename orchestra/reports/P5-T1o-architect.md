# P5-T1o SK4 robust measurement OPEN (D-188) — architect — DONE
Brief: briefs/P5-T1o-architect-sk4-open.md · Cost: 84,105 tokens, 30 tool uses, 353 s (from the agent's returned usage)
- Added OPEN-109 (pending human) under a new heading after OPEN-106..108, plus a change-log line; nothing else changed.
- Per-day RSS: the child records VmRSS at all 33 day boundaries (samples[d]["rss_bytes"]) but result.json is removed
  with the scratch dir; tests keep only max drift and day-3 RSS. Only 0000000174's failure message lists days
  3, 7, ..., 31: drift 0, 51.2, 91.4, 87.0, 87.8, 104.5, 95.3, 51.4 MB -> rise to ~day 11 (SK7 population ramp
  100k -> 220k), level, then fall; drift from day 11 <= 17.2 MB.
- Options (a) median of 3 runs (+18-20 min GPU), (b) slope over days 3-32, (c) (b) + max reported, (d) as is,
  (e) architect: baseline B = median RSS(10..12); gate max over d >= 10 of RSS(d) - B <= 100 MB AND 29·slope(10..32)
  <= 100 MB; report per-day list, day-3 max drift and slope. Limit 100 MB unchanged in all.
- Architect recommends (e) over the conductor's (b)/(c): (b) counts the day 3-10 ramp (~53.5 MB of the limit in
  0000000174) and halves a step at the wrap (a leaked pair at the wrap, 116.4 MB, would pass at ~61 MB).
  Conductor now recommends (e) too.
- Contract issue: SK4 says "100 MB is below one record staging buffer (58.2 MB)" — wrong way round; a single leaked
  record passes under any 100 MB rule; a pair fails under a max rule. Fix with the decision.
- Noticed: the test should record the full per-day RSS list (record_property) under any option but (d).
