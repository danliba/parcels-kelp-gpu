# P5X-1b integration-engineer report: TM2 bounded measurement and proposed A1 epsilon (D-231)

Brief: orchestra/briefs/P5X-1b-integration-engineer-tm2-measurement.md. Saved by the conductor from the hand-back
(condensed; numbers the agent's). Evidence: /home/danliba/bench-runs/p5x1b-evidence/ (hist*.py, gs1_instr2.py,
run_one.py, gpu_burner.py, analysis scripts, runs/r01-r10 with rec.json, gs1.json, smi.csv at 200 ms, meta.json,
child.log).

Cost: 107,723 tokens, 81 tool uses, 2,184 s. One measurement pass; nothing in the repo changed; nothing committed.

## Result
Excursion NOT reproduced. 10 instrumented GS1 runs (quiet, back-to-back, 90-600 s idle at P8 first, 6 busy CPU
processes, a competing CUDA context): 4,320 gathers, 200 scatters, 142 step launches, 4 W uploads; no launch reached
event/host 1.0. Tight-bracket gather max 0.9614; stock-path (G4.5's own host_s) gather max 0.9529. Normal ratio
0.945-0.961 (event clock ≈ 5 % slow), no dependence on graphics clock (1920-1950 MHz medians 0.9495-0.9531), P-state,
power (r = 0.01) or throttle flag. One control-probe outlier 1.0235 (1 of 1,356; a late host stamp, not the mechanism).

## History (corrects the conductor's "10 of 35 / 37")
Real TM2 excursions: 4 runs (gpu 294, 295, 296, 368). gpu 17 = stub NotImplementedError; gpu 34, 46, 57, 60, 61 =
"GS1 child failed (rc 1)". About 30 evaluated runs: 26 pass, 4 fail (≈ 13 % per run). All 4 failures between UTC
00:30 and 01:46 (no passing run in that window; untested correlation). Failing launches: the last gather chunk of a
d2h (n = 164,992, 52-55 ms), consecutive steps (13/14, 25/26, 6/7, 15/16); visible ratios 1.0045-1.0140 (+0.23 to
+0.75 ms); P5-B4: up to 1 ms above (≈ 1.02). The result JSONs keep no per-launch rows (truncated message only).

| gpu run | UTC | TM2 | bad launches | first listed (event/host) | LT1 longest s | step med / p95 s |
|---|---|---|---|---|---|---|
| 294 | 12-12 00:30 | fail | 10 | gather s13, 1.0061 | 0.1322 | 0.10397 / 0.21296 |
| 295 | 12-12 01:42 | fail | 7 | gather s25, 1.0131 | n/a | n/a |
| 296 | 12-12 01:46 | fail | 12 | gather s6, 1.0140 | n/a | n/a |
| 368 | 12-13 01:15 | fail | 8 | gather s15, 1.0045 | 0.1270 | 0.10381 / 0.21292 |
| 369 | 12-13 07:24 | pass | 0 | - | 0.1177 | 0.10378 / 0.21124 |

## Impact on other G4.5 timings
None seen: in failing runs the step-kernel median / p95 equal the passing runs' (0.10397, 0.10381 vs 0.10378-0.10382;
a +5 % event-clock shift would read ≈ 0.109). LT1 0.127-0.132 s vs the 0.5 s bound. Only the last gather chunk of a
d2h is exposed (other kinds resolve later with large host slack: stock-path ratios ≤ 0.26).

## Proposal (human decides; nothing applied)
A1 `event_s <= host_s * (1 + eps)`: recommended eps = 0.05 (≈ 2.5x the worst excess seen, still catches a ≥ 6 %
excess, unit errors or a non-enclosing event pair); tighter option eps = 0.03. Expected false failures: 0 of ≈ 30
historical runs at either value (rule-of-three bound ≈ 10 %/run at 95 %). Contract sentence: "The CUDA-event clock and
the host perf_counter clock are independent; they agree only to a few percent (the event clock typically reads about
5 % slow on this machine, with rare transients to about +2 %). For every timed launch the event time is therefore
required to satisfy event_s <= host_s * (1 + eps) (eps set by the human), not event_s <= host_s; host_s is measured
over an interval that encloses the event pair." A2: only `event_s >= 0.5 * host_s` for the last gather chunk of a d2h
would be meaningful; not recommended generally.

## Contract issues / out of scope
G4.5 JSONs keep no per-launch rows: suggest the test record max(event_s / host_s) and the count ≥ 1.0 as
record_property (test change, not done). A night-time check (UTC ~01:00) with the same instrumentation would test the
window correlation (host-side cause: Windows scheduled task / WSL clocksource).
