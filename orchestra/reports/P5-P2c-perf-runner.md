# P5-P2c PW10 BC13 pair + D-196 identity — perf-runner (haiku, low)
Brief: briefs/P5-P2c-perf-runner-pw10-pair.md · Cost: 38,254 tokens, 31 tool uses, 1,010 s (from the agent's returned usage)
## Result
PARTIAL: stopped at its 30-turn limit (no report). 23 of 30 probes written (100k and 1M B/C r1-r5; 2M B r1-r2, C r1),
in /home/danliba/bench-runs/case2/json-pw10/. Identity not started. Brief gap (conductor): 30 runs + identity exceed
maxTurns 30 -> P5-P2c2 finishes; the conductor computes the table.

## P5-P2c2 — finish (2026-12-11) — DONE
Brief: briefs/P5-P2c2-perf-runner-pw10-finish.md · Cost: 21,283 tokens, 13 tool uses, 439 s (from the agent's returned usage)
7 remaining 2M probes (exit 0; C_r2 / B_r3 started before the notice, serialised by the driver's lock: no measured
overlap); identity run exit 0, identity_case2 verdict "identical" (exit code not captured by the agent; JSON verdict read
by the conductor). Table and verdict: orchestra/perf/P5-G5.6-bench-case2.md section "P5-P2c PW10 pair".
