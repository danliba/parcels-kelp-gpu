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

**Part P brief (conductor, 2026-12-13, D-233).** Rewrite docs/figures/plot_g56_public.py to produce
docs/figures/g56-benchmark-case2.png in the SAME STYLE as docs/figures/g46-benchmark-case1.png (read
docs/figures/plot_g46_public.py and view that PNG): three panels — execute time, speedup of fork GPU (execute_s
ratio), GPU cost per particle-step — log x axis 1e3..2e6, same colours / markers / fonts / title style.
Content: layout (a) only. Series and points (status ok, 30-day runs only, from /home/danliba/bench-runs/case2/json):
- fork GPU (RTX 2060): after tuning only, eebdf70c `_final` JSONs at 1k, 10k, 1M, 2M — 100k LEFT OUT (gap; D-232).
- fork CPU (6 cores): the existing layout (a) 1M and 2M runs (pre-tuning; code = 425a16e1); caption says so.
- KELP (6 cores): layout (a) 1k, 10k, 100k (the month run, tag month; NOT the 1-day file), 1M, 2M.
- WY GPU (comparison): layout (a) 1k, 10k, 100k, 1M (2M not run).
- stock Parcels (1 core): legend entry kept for consistency with g46 only if a point exists; it has none (1k stopped by
  R-007 on day 9) — say so in the caption instead.
- Panel 2: fork GPU vs fork CPU (1M, 2M; mark as GPU after tuning vs CPU pre-tuning, e.g. dashed + caption),
  fork GPU vs KELP, WY GPU (comparison) vs fork CPU only if both exist at that N (as g46). Panel 3: fork GPU and WY
  only, ns per RELEASED particle-step (execute_s x 1e9 / particle_steps_released).
- No before/after mixing for fork GPU (no `_pre` points, no 425a16e1 / 4e8eb57e GPU points). Legends OUTSIDE the plot
  areas (one shared legend below the panels, no frame). Missing data = gap.
- Caption (short, like g46): durations by time.perf_counter; cores per code; layout (a), 30 days, dt 1200 s, daily
  releases (October 2013); ONE line: KELP releases all particles at t = 0 (more particle-steps than the other codes;
  not like-for-like); fork CPU points are pre-tuning (425a16e1); fork GPU 100k omitted (whole-run time at this size
  varies between runs; under investigation); stock Parcels stopped at 1k on day 9 (R-007), not plotted; WY 2M not run.
- Labels: the comparison fork only ever "WY GPU (comparison)"; no person's name anywhere (labels, title, caption,
  code comments). D-232 (b): rename internal identifiers "wyatt" -> "wy" in this script; the only allowed remaining
  occurrence is the file-name pattern needed to match the JSON files on disk (case2_wyatt_gpu_*.json) — say so.
Command: `orchestra/bin/run python docs/figures/plot_g56_public.py /home/danliba/bench-runs/case2/json
docs/figures/g56-benchmark-case2.png` from /home/danliba/parcels-gpu (adjust if the script's arguments differ; state
the command). View the PNG with Read. Files you may write: docs/figures/plot_g56_public.py,
docs/figures/g56-benchmark-case2.png. Nothing else; no commit. Same rules as part D. Attempt budget 2.
