# P5-P0d Part C perf-runner report (stock Parcels, layout (a), D-193; report only) — STOPPED

Brief: orchestra/briefs/P5-P0d-perf-runner-ladder.md (addenda 4, 5). Saved by the conductor from the agents' hand-backs.

Cost: attempt 1 21,449 tokens, 6 tool uses, 17 s (stopped: guard refused a read-only sed of bench/case2.py; nothing run);
attempt 2 65,349 tokens, 22 tool uses, 126 s. Total 86,798 tokens. Attempt budget 2 of 2 used.

## Result (attempt 2)
Stock (a) 1k month, W2 worktree @ 17fc9469, exact addendum 5 command: status error, rc 1, wall 59.03 s, peak RSS tree
5,829,388 kB. `KeyError: 'time'` in bench/case2.py RecordGridEdge (W2 line 411; main line 420:
`np.asarray(particles.time)[hit]`; stock's ParticleSetView has no field `time`). The 1-day smoke never hit a grid edge
(code 52), so this path was untested on real data (W2 report: "error_grid_edge path tested with a faked worker only").
Deterministic: not retried. 10k / 100k / 1M not run (no 1k rate for the precheck).
JSON /home/danliba/bench-runs/case2/json/case2_parcels_stock_a_1000.json; log /home/danliba/bench-runs/case2/stock_a_1000/run.log.

Figure: our GPU head 1k / 10k copied (cp -n) from json-final into json/ and now plotted ("after tuning, eebdf70c");
figures re-run (scripts unchanged).

## Contract issues (agent)
1. perf-runner has no Edit tool (conductor's brief error): the perf section / JSON key were not written; the conductor
   appended a short Part C note to P5-G5.6-bench-case2.md.
2. Stock driver bug above: needs an integration-engineer fix (bench/ only) before Part C can run.
3. Figure caption says "Not plotted (status not ok): none" although the stock error JSON was skipped (the scripts
   treat it as "not a 30-day run"). Script issue, not changed.
4. Pre-tuning 1k / 10k (`_pre` files) not plotted; only `_final` copied (as the addendum asked).
