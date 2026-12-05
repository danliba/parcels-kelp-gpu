# P5-P1-3 cold-read pair + G5.2 — perf-runner — DONE (report; conductor notes below)
Brief: briefs/P5-P1-perf-runner.md Part 3 · commit 4e8eb57e (fixed checkout gates-4e8eb57e)
Cost: 85,058 tokens, 24 tool uses, 1,596 s (from the agent's returned usage). Files orchestra/perf/P5-G5.2-prefetch.md/.json.
- Warm 2M month (extra partner, OPEN-99 (b)) and cold-read 2M month: both ok. Reader median warm 0.358 s, cold 0.494 s
  (drop 0.1 ms median) -> DW2 (4) cold evidence achieved. Slowest cold record 12.7 s (record 10).
- late_count 0 in both; waits after setup > 1 ms at steps 1, 84, 156 (≈ 8-17 ms) in both runs; the wait list covers
  steps 0-199 only (later steps via wait_total only). DW3 margin not computable from the JSON (no compute-before-load
  field). Baseline warm 2M JSON (425a16e1) reader median 1.54 s (vs 0.36 s at the head; no cause in the JSON).
- Test idea (ii) day-30 dumps not compared (identity tool merges next; dumps kept).

## Conductor notes (G5.2 is R; for the human at the gate)
1. DW2 (5): "the GPU never waits on disk" cannot be stated: late_count is 0 everywhere, but wait_s > 0 at a few steps
   after setup (≈ 8 ms at steps 84 and 156 = 12 steps after each day boundary, i.e. the first 4-hourly output of a new
   day, and 8-17 ms at step 1), in warm and cold runs alike, so the waits are not disk reads. Listed as DW2 (5) asks.
2. Evidence gaps: DW3's margin is not in the run JSON, and the per-step wait list stops at step 199 of 2160. Both are
   bench-recording gaps; a later G5.2 refresh (e.g. after tuning) needs them recorded. Candidate small bench task.
3. Test idea (ii): run the identity tool on the two day-30 dumps once the bench branch is merged (cheap; CPU only).
