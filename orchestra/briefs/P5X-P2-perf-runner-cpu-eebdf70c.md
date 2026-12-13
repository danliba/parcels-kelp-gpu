# P5X-P2 — perf-runner — fork CPU case 2 at eebdf70c, layout (a), 1k-2M (D-235 (1))

**Goal.** Our CPU build has case 2 month runs only before tuning (1M, 2M; code of 425a16e1). Run fork CPU at the
after-tuning commit eebdf70c, layout (a), N = 1k, 10k, 100k, 1M, 2M, so the case 2 figure can show both fork builds at
one commit. Report only (never part of BC8, BC13, PW8 or a gate).

**Runs** (in this order, one at a time, background, wait for each completion notice), from the clean checkout
/home/danliba/bench-runs/gates-eebdf70c:
`env -C /home/danliba/bench-runs/gates-eebdf70c /home/danliba/bench-runs/gates-eebdf70c/orchestra/bin/run python
/home/danliba/bench-runs/gates-eebdf70c/bench/case2.py run --build cpu --layout a --n <N> --release-file
/home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz --out-dir /home/danliba/bench-runs/case2/cpu_a_<N>_head
--json-dir /home/danliba/bench-runs/case2/json --tag head`
(never overwrite an existing JSON: the tag makes the names new; the driver takes the machine lock itself; do NOT wrap
it in lock.py). Expected execute time from the pre-tuning runs: 1M ≈ 3,590 s, 2M ≈ 6,870 s; smaller N much less.

**Timing window.** D-234: no timing runs between 01:30 and 03:00 CET. Before each run, check `date` and estimate its end
(1M ≈ 1 h 5 min wall, 2M ≈ 2 h wall, smaller N ≤ 15 min); if it could reach 01:30, do not start it: report and stop
(the conductor restarts after 03:00). Precheck before 1M and 2M: free -m (pre-tuning 2M peaked 5.96 GB RSS tree), df -h /.

**Record** (per run): status, execute_s, wall_total_s, particle_steps_released, ns per released particle-step
(execute_s x 1e9 / released), peak RSS tree, output bytes, rows, commit, bench_dirty; side by side with the pre-tuning
1M / 2M (case2_cpu_a_1000000.json, case2_cpu_a_2000000.json) as information only. Put the section text in your final
message (the perf-runner has no Edit tool; the conductor appends it to orchestra/perf/P5-G5.6-bench-case2.md).

**Files you may write.** Outputs under /home/danliba/bench-runs/case2/ (new out-dirs, new tagged JSONs). No repo file.
**Rules.** Read files only with Read; ONE simple command per Bash call (no heredocs, pipes, `&&`, `cd`); never kill
processes; a refused command: stop and report; no commit. **Attempt budget.** 2 per run. Final message: section 8
report; saved by the conductor as orchestra/reports/P5X-P2-perf-runner.md.

**Addendum (2026-12-13, D-237).** Fork CPU at 1k, 10k and 100k is timed by P5X-P3 (warm, same conditions as the other codes). This task runs only N = 1M and 2M (in that order); pre-read the five input files with dd before each run as P5X-P3 defines it, and record free -m before / after.
