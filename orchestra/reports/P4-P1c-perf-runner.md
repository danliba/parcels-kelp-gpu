# P4-P1c — perf-runner — G4.6 benchmark figure (human request 2026-12-01)

Cost: 26,545 tokens, 8 tool uses, 40 s.
Brief: orchestra/briefs/P4-P1c-perf-runner-g46-figure.md. No benchmark runs; no number changed.
Files: orchestra/perf/plot_g46.py (new; args: P4-G4.6 dir, P2b dir, out PNG; picks up wyatt_gpu_<N>.json
automatically; plots only status ok), orchestra/perf/P4-G4.6-benchmark.png, orchestra/perf/P4-G4.6-bench-case1.md
("## Figure" section appended: image link + caption with the perf_counter vs time.time (N9-2) note). 1 script attempt.

Speedup plotted (execute_s ratio):
| N | GPU vs fork CPU | GPU vs KELP |
|---|---|---|
| 1k | 22.32 | 13.81 |
| 10k | 20.26 | not run |
| 100k | 15.85 | 12.67 |
| 1M | 13.00 | not run |
| 2M | 13.17 | not run |
Notes: KELP and stock only at 1k and 100k (OPEN-65 a); the G0.3 stock 2M run (P2b) has status error and is not drawn;
fork GPU has no G0.3 baseline; no Wyatt series yet (P4-P1b). Conductor viewed the PNG: three panels render, caption
footer present.
