# P5-P1f case 2 benchmark figure — perf-runner — DONE (report only)
Brief: briefs/P5-P1f-perf-runner-g56-figure.md (+ addenda 1-3) · Cost: run 1 75,931 tokens / 17 tools / 142 s; run 2
25,397 / 7 / 34 s (from the agents' returned usage).
- Run 1: orchestra/perf/plot_g56.py, P5-G5.6-benchmark.png (14 points; case2_kelp_a_100000.json skipped, 1 day; no
  non-ok runs). Stopped on an auto-mode refusal of `sed ... > docs/figures/plot_g56_public.py` (recorded, not retried).
- Run 2: docs/figures/plot_g56_public.py by the Write tool (one label change), docs/figures/g56-benchmark-case2.png
  (viewed: no name). Edit tool unavailable to the agent -> the conductor added the Figure section to the G5.6 md.
- Plotted: fork GPU speedup over fork CPU 11.7-12.2 (a/b/c, 1M/2M); vs KELP (a) 1M 21.4 (different bases); ns per
  released p-step fork GPU (a) 710.4 / 268.2 / 256.2 (100k / 1M / 2M), (b) 271.0 / 267.2, (c) 215.4 / 203.8; WY (a)
  1M 549.6. All fork GPU points before tuning (425a16e1).
