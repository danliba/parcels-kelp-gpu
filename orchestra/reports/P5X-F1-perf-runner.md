# P5X-F1 perf-runner report — part D (detailed internal case 2 figure)

Brief: orchestra/briefs/P5X-F1-perf-runner-case2-figures.md (addendum 1). Saved by the conductor from the hand-backs.

Cost: attempt 1 75,850 tokens, 18 tool uses, 93 s; attempt 2 49,643 tokens, 12 tool uses, 83 s. Total 125,493. Budget 2/2.

Result (not committed; awaiting the human's look, together with the public version):
- After-tuning fork GPU layout (a) 1k-2M (eebdf70c) plotted: the 100k / 1M / 2M `_final` JSONs copied with cp -n from
  json-final into /home/danliba/bench-runs/case2/json (1k / 10k were there).
- The "faded line" was KELP layout (a) seen through panel 1's semi-transparent legend; legends now one shared legend
  below the panels (no frame, ncol 5); the KELP line shows in full.
- Panel 2 after-tuning GPU-vs-CPU ratio kept and relabelled "fork GPU after tuning (eebdf70c) vs fork CPU (commit
  0d52c893), layout a" (the commit the CPU JSON records). Conductor check: 0d52c893 and 9ab1c088 (CPU a / b JSONs) are
  orchestra-only commits on top of 425a16e1 (`git diff --stat 425a16e1 <c> -- src bench` empty), so the CPU code is
  425a16e1's; the case 2 report notes this caveat (section 6, line ~212; bench_dirty true for CPU a 1M).
- Script orchestra/perf/plot_g56.py rewritten whole (legend, cpu_desc / fork_ratio_label helpers, docstring); other
  series, labels and caption unchanged. PNG orchestra/perf/P5-G5.6-benchmark.png.

# Part P (public figure, D-233)

Cost: 54,686 tokens, 16 tool uses, 80 s (attempts 2 of 2). Not committed; shown to the human.
docs/figures/plot_g56_public.py rewritten (g46 style, three panels, layout (a), shared legend below, caption 4 lines);
docs/figures/g56-benchmark-case2.png. Command: `orchestra/bin/run python docs/figures/plot_g56_public.py
/home/danliba/bench-runs/case2/json docs/figures/g56-benchmark-case2.png` (from /home/danliba/parcels-gpu).
Points: fork GPU eebdf70c 1k 32.18 s, 10k 108.86 s, 100k omitted, 1M 218.74 s, 2M 424.29 s; fork CPU (pre-tuning)
1M 3,587.34 s (JSON commit 0d52c893, bench_dirty true; src = 425a16e1), 2M 6,869.79 s (425a16e1); KELP 1k-2M
(100k month run); WY 1k-1M; stock none (caption). Panel 2: GPU vs CPU 16.40 / 16.19 (dashed), GPU vs KELP 11.76,
3.72, -, 29.26, 28.29, WY vs CPU 1M 5.85. "wyatt" remains only in the docstring note and the four WY file names.
