# P5X-F1 — perf-runner — case 2 figures: detailed (internal) version now; public version after the human's answers

**Goal (part D, now).** Update the detailed internal figure orchestra/perf/P5-G5.6-benchmark.png (script
orchestra/perf/plot_g56.py): everything as now, plus (1) our GPU after-tuning points at 100k, 1M, 2M (layout a,
commit eebdf70c), alongside the existing after-tuning 1k / 10k, so the after-tuning series runs 1k-2M; (2) the
unlabeled faded line removed or labeled (panel 1 "execute time": the faded green line from ~1e4 to ~1e6 — find which
series draws it, e.g. a KELP layout (a) segment across a gap, and either drop it or give it a legend entry; state which
in the report). Keep every other series, label and caption; update the caption only where the content changed.

**Data.** Plot scripts read /home/danliba/bench-runs/case2/json/. Copy with `cp -n` (never overwrite, move or delete)
from /home/danliba/bench-runs/case2/json-final/: case2_gpu_a_100000_final.json, case2_gpu_a_1000000_final.json,
case2_gpu_a_2000000_final.json (the 1k / 10k `_final` files are already in json/). Check how the script labels `_final`
files ("after tuning (commit eebdf70c)") and that it reads the commit from the JSON. Do not copy the `_pre` or `_probe`
files.

**Part P (public, later — do NOT do it now).** The conductor will send a second brief once the human answers the
open questions (fork CPU after tuning; our GPU 100k point).

**Read.** orchestra/perf/plot_g56.py, orchestra/briefs/P5-P1f-perf-runner-g56-figure.md (commands, conventions),
orchestra/perf/P5-G5.6-bench-case2.md "Figure" section, orchestra/perf/P5-P4-final-ladder.md (after-tuning runs).

**Files you may write.** orchestra/perf/plot_g56.py (edit with the Write tool: read the whole file, write it back
whole), orchestra/perf/P5-G5.6-benchmark.png, and the cp -n copies above. Nothing else; no commit. Do not touch
docs/figures/.

**Command.** The P5-P1f internal command (`orchestra/bin/run python orchestra/perf/plot_g56.py /home/danliba/bench-runs/
case2/json ...` as in that brief), from /home/danliba/parcels-gpu. View the PNG with Read and describe it.

**Rules.** Read files only with the Read tool; ONE simple command per Bash call (no heredocs, pipes, `&&`, `cd`); Python
only via orchestra/bin/run. A refused command: stop and report. Attempt budget 2. Labels: the comparison fork may be
named as now in the internal figure. Final message: section 8 report with what the faded line was, what you changed in
the script (summary of the diff), the list of plotted series, and the PNG path. Saved by the conductor as
orchestra/reports/P5X-F1-perf-runner.md.

**Addendum 1 (conductor, 2026-12-13, part D attempt 2).** Attempt 1: after-tuning 1k-2M points added via the JSON copies;
the "faded line" is KELP layout (a) drawn under panel 1's semi-transparent legend; no script change kept. Now:
(1) move every panel's legend OUTSIDE the plot area (e.g. one shared legend below the panels or to the right; nothing
may cover data), so the KELP line shows fully; (2) panel 2's "fork GPU vs fork CPU, layout a, after tuning" speedups
divide eebdf70c GPU times by 425a16e1 CPU times (no CPU run after tuning exists): label that series explicitly as
"fork GPU after tuning (eebdf70c) vs fork CPU before tuning (425a16e1)" or drop it; state which. Do the same check for
every other "after" ratio (KELP / WY are external codes: no commit issue). Keep all other content. Caption: add one
line only if a label is not self-explanatory. Final attempt (2 of 2).
