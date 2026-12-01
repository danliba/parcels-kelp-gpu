# P4-P1c — perf-runner — G4.6 benchmark figure (human request, 2026-12-01)

**When.** After P4-P1 has handed back (its result files in orchestra/perf/P4-G4.6/ complete, report
orchestra/perf/P4-G4.6-bench-case1.md written). No benchmark runs in this task; it only reads result files.

**Goal.** Add a figure orchestra/perf/P4-G4.6-benchmark.png to the G4.6 report, in the style of the P2b / G0.3 plot
(orchestra/perf/P0-G0.3-cpu-baselines.png, made by orchestra/perf/plot_g03.py), from this sweep's own result files:
1. Panel 1: execute time (`execute_s`) vs particle count, log-log, for fork GPU (fork_gpu), fork CPU (fork_cpu), KELP
   (kelp) and stock Parcels (parcels_stock): fork sizes 1k-2M, KELP and stock at the sizes run in P4-G4.6. The G0.3
   baselines (orchestra/perf/P2b/<contender>_<N>.json, same contenders) as faint lines (low alpha, same colour, dashed)
   for reference.
2. Panel 2: speedup of fork GPU over fork CPU, and over KELP, vs particle count (only at N where both exist in P4-G4.6;
   say in the caption if a speedup uses a G0.3 value instead — preferably it doesn't).
3. Panel 3: GPU ns per particle-step (`ns_per_particle_step`) vs particle count.
A sweep entry whose status is not "ok" (kill / timeout / failure) is not plotted as a point; mark it in the caption.
Optional series: if orchestra/perf/P4-G4.6/wyatt_gpu_<N>.json files exist (they will after P4-P1b), plot them as an
extra series in panels 1 and 3 (and its speedup vs fork CPU in panel 2) — the script must pick them up automatically
so P4-P1b can re-run it unchanged.
Caption (in the report, under the figure; also a short suptitle): case (W10, 10 days, dt 1200 s, 720 steps), hardware
(RTX 2060, i5-9400F), core counts per contender as in BR4, and the clock note: "P4-G4.6 durations by
time.perf_counter; the faint G0.3 baselines were timed with time.time (N9-2)".

**Files to read.** orchestra/perf/plot_g03.py; orchestra/perf/P4-G4.6/*.json; orchestra/perf/P2b/*.json;
orchestra/perf/P4-G4.6-bench-case1.md; orchestra/perf/P0-G0.3-cpu-baselines.md (the clock mark).
**Files you may write.** orchestra/perf/plot_g46.py (new plotting script, like plot_g03.py: paths as arguments,
reads JSON, writes the PNG), orchestra/perf/P4-G4.6-benchmark.png, and orchestra/perf/P4-G4.6-bench-case1.md (add a
"Figure" section with the image link and caption only; change no number in it). Nothing else; do not commit.
**Command.** `orchestra/bin/run python orchestra/perf/plot_g46.py orchestra/perf/P4-G4.6 orchestra/perf/P2b orchestra/perf/P4-G4.6-benchmark.png`
from /home/danliba/parcels-gpu. Look at the PNG (Read tool) before handing back.
**Contract sections.** MERGE_SPEC BR3 / BR4 (fields, environment block) — grep "^| BR".
**Tests.** None (report artefact).
**Attempt budget.** 3 script attempts.
**Dependencies.** P4-P1 handed back.
**Out of scope.** New benchmark runs; changing any number in the report; Wyatt's runs (P4-P1b).
**Report.** Final message: the files written, the speedup values plotted (table), anything missing. Hand it back once.
Saved by the conductor as orchestra/reports/P4-P1c-perf-runner.md.
