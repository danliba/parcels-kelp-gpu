# P5-P1-4 soak G5.8 — perf-runner — DONE (report; R gate)
Brief: briefs/P5-P1-perf-runner.md Part 4 · main 8afbc759 (fixed checkout gates-8afbc759), dirty false
Cost: 138,930 tokens, 26 tool uses, 9,039 s (from the agent's returned usage). File orchestra/perf/P5-G5.8-soak.md; JSON
/home/danliba/bench-runs/soak_json/soak_gpu_100d_g58.json.
- Status ok, exit 0, flags sk3 / sk4 / sk5 / late_count / restart_difference all false. Wall 9,538 s (2.65 h; SK9 GPU
  estimate 53 min), execute 8,519 s, kernel total 2,471 s.
- SK2 capacity 2,475,000 ok; SK3 drift 0 B (ledger 609.5 MB = plan); SK4 (D-191) B = 6.214 GB (days 29-31), max part
  2.6 MB, 71·s = −577 MB (RSS falls to 5.35 GB by day 100); SK5 no violations; SK6 30.5 pair 2,244,000 ids and 61.5
  pair 2,178,000 ids, 0 differences each; late 0 every day; wrap reads ≤ 0.35 s; peak RSS tree 7.24 GB.
- Deviation: the agent edited its own report once with an inline `python3 -I -c` (not via the run wrapper). Recorded.

## Conductor notes (for the human at the gate)
1. Host time dominates the soak: SB1 0.831 s per step at ≈ 1.9 M live (kernel 0.393 s), GPU idle 71 %; the probe's SB1
   at 2M was 0.170 s. The soak's per-step host time includes daily releases, sweeps and output writes, which the
   1-day probe barely sees. Direct input to PW9 (D-197): measure where the soak's host time goes before choosing PW9's
   change. This explains the 2.65 h wall vs the 53 min GPU estimate.
2. analysis.live_expected lists 1,980,000 from boundary 29, but the samples show 1,914,000 (= SK1's steady value;
   1,980,000 is SK1's in-day maximum). sk5 reports no violation, so the list is not used as a check; driver wording /
   SK7 count facts go to the next architect pass (already queued: "SK7 count facts").
