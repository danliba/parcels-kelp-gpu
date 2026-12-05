# P5-P1f — perf-runner — G5.6 case 2 benchmark figure (human request, 2026-12-04)

**When.** Between gate runs (the conductor spawns it when no gates run is active). No benchmark runs; read-only from
existing result files; plotting only.

**Goal.** orchestra/perf/P5-G5.6-benchmark.png in the style of orchestra/perf/P4-G4.6-benchmark.png (three panels,
16×5 in, dpi 130), by a COPY of orchestra/perf/plot_g46.py adapted as orchestra/perf/plot_g56.py (plot_g46.py itself
unchanged). Inputs: /home/danliba/bench-runs/case2/json/case2_<build>_<layout>_<N>.json (month runs only; NOT the
`_probe_` files, NOT case2_kelp_a_100000.json, which is a 1-day test). Only status "ok" points; list any non-ok on stdout.
One colour per code (our GPU = fork_gpu, our CPU = fork_cpu, KELP, WY), one marker per layout (a, b, c).
1. Panel 1, log-log: execute_s vs particles. Our GPU at 100k, 1M, 2M for (a) and 1M, 2M for (b), (c); our CPU at 1M,
   2M for (a), (b), (c) (lines per code+layout); KELP (a) 1M and WY (a) 1M as single points.
2. Panel 2: speedup our GPU vs our CPU (execute_s ratio) per layout at 1M and 2M; line at 1.
3. Panel 3, log-log: our GPU ns per particle-step vs particles per layout, WY (a) 1M as a point. Use ONE basis for all
   points: ns per RELEASED particle-step (execute_s × 1e9 / particle_steps_released, as G5.6 section 12 uses for both
   fork_gpu, 268.2 at (a) 1M, and WY, 549.6). Read the field names from the JSONs; if a fork JSON lacks the released
   count, compute it as G5.6 does and say how. State the basis on the axis label.
Suptitle: case 2 (Peru, M31 records 0-30, 30 days, dt 1200 s, daily releases, output every 4 h), RTX 2060, i5-9400F,
cores per code (BR4). Caption (fig.text, as in plot_g46): "Durations by time.perf_counter. Not like-for-like: KELP
releases all particles at t = 0 (no release schedule), uses its own W treatment and writes one NetCDF; WY GPU
(comparison) uses stock Parcels' RK4 with W read from file, deletes particles on error and runs one execute. Report
only; neither is part of any gate."
Public copy: docs/figures/plot_g56_public.py (a copy with the comparison fork labelled exactly "WY GPU (comparison)",
no person's name anywhere in labels, title or caption) writing docs/figures/g56-benchmark-case2.png. The internal
figure may label it "Wyatt fork GPU (comparison candidate)" as the P4 one does. Do not touch README.
Add a "Figure" section (image link + caption only, no number changed) to orchestra/perf/P5-G5.6-bench-case2.md.
Look at both PNGs with the Read tool before handing back.

**Commands.** `orchestra/bin/run python orchestra/perf/plot_g56.py /home/danliba/bench-runs/case2/json
orchestra/perf/P5-G5.6-benchmark.png` and the same for the public script, from /home/danliba/parcels-gpu.
**Files you may write.** orchestra/perf/plot_g56.py, orchestra/perf/P5-G5.6-benchmark.png, docs/figures/plot_g56_public.py,
docs/figures/g56-benchmark-case2.png, orchestra/perf/P5-G5.6-bench-case2.md (Figure section only). Do not commit.
**Read.** orchestra/perf/plot_g46.py, docs/figures/plot_g46_public.py, orchestra/perf/P5-G5.6-bench-case2.md (sections
on runs, KELP point, section 12), the JSONs above; DECISIONS D-172 (label). **Attempt budget.** 3 script attempts.
**Rules.** Read files with the Read tool; one command per Bash call; a refused command: stop and report.
**Report.** Final message: files written, the plotted values (table: code, layout, N, execute_s, speedup, ns/p-step
released), anything missing. Saved by the conductor as orchestra/reports/P5-P1f-perf-runner.md.

**Addendum (conductor, D-192).** Extra WY / KELP month runs may exist (WY (a) 100k, (b) 1M, (c) 1M; KELP (a) 100k as
case2_kelp_a_100000_month.json, (c) 1M). The scripts pick up every status-ok WY and KELP month run automatically, one
marker per layout as for our builds (lines only where a code has more than one N in a layout), and skip
case2_kelp_a_100000.json (1-day test; select by the JSON's days == 30 if that field exists, else by name). Panel 3: WY
points at every layout present (released basis); KELP stays out of panel 3 (different basis), say so in the caption.
Rerunning the scripts later must need no change.

**Addendum 2 (conductor, D-193).** Also pick up the ladder (layout (a)): our GPU 1k, 10k; KELP 1k, 10k, 100k (month),
2M; WY 1k, 10k, 100k; stock Parcels ("stock Parcels (1 core)", colour as in plot_g46) 1k, 10k, 100k, 1M from
case2_parcels_stock_a_<N>.json (and any `_ladder` / `_month` tagged files; prefer the month run when both exist).
Non-ok runs (e.g. a stock error_grid_edge) are not plotted and are named in the caption. Panel 2 may add speedup of our
GPU over KELP and over stock at layout (a) where both exist (state the different particle-step bases). Caption adds:
"stock Parcels: AdvectionRK4_3D, W from file, 1 core, deletes on error (R-010, R-011)".

**Addendum 3 (conductor, D-195).** Our GPU on layout (a) is shown twice when both exist: "before tuning" (4e8eb57e /
baseline commit: 1k, 10k ladder + 100k, 1M, 2M baseline months) and "after tuning" (the merged tuned commit: 1k-2M),
distinguished by line style and labelled with their commits; select by the JSON's fork commit (or tag), never by file
date. Speedup / ns panels show both. Other codes once.

**Locking rule (conductor, 2026-12-05).** This task runs no benchmark. If any later version runs bench/case2.py,
bench/profile_g59.py or bench/soak.py: never wrap them in orchestra/bin/lock.py (they take the locks themselves; an
outer lock deadlocks them), overriding .claude/agents/perf-runner.md line 16 for these drivers.
