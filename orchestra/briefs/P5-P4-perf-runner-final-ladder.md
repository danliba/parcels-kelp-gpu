# P5-P4 — perf-runner — final G5.6 re-run: BC13 (7) ladder, PW8 cumulative factor, D-195 before / after ladder (report only)

**Goal.** Measure the merged Phase 5 head against the BC8 baseline: our GPU, layout (a), month runs (BC1 settings) at
100k, 1M, 2M (BC13 (7) / PW8), the layout (b) 1M probe (OPEN-85 (c)), and the D-195 (2) 1k / 10k points before and after
tuning. Numbers only; the conductor reads them. No gate reads any of this.
**Builds (fixed checkouts; use each one's own absolute orchestra/bin/run and bench/case2.py path, no cd).**
- HEAD = main eebdf70c (all tuning + reader fix + built-in lifetime merged): /home/danliba/bench-runs/gates-eebdf70c.
- PRE = pre-tuning 4e8eb57e: /home/danliba/bench-runs/gates-4e8eb57e (only for the 1k / 10k "before" points).
**Files to read.** MERGE_SPEC rows BC1, BC8, BC12, BC13 ((7) and the note), PW8 (grep "^| BC8", "^| BC12", "^| BC13",
"^| PW8"); OPEN-86's 2026-12-05 note (grep "^| OPEN-86"); DECISIONS D-195; orchestra/perf/P5-G5.6-bench-case2.md sections
1, 4, 5, 9 and "BC8 re-check" (baseline figures and table format); bench/README.md (case2.py run, release, --probe);
orchestra/briefs/P5-P0d-perf-runner-ladder.md (release-file step and the locking rule).
**Steps, in this order (one heavy run at a time; each a new background process; wait for its completion notice).**
0. BC12 precheck line (free -m, df -h /, rows ≈ 94·N, time 1116·N × 175-700 ns). If memory or disk is short: stop, report.
1. HEAD months, layout (a), 100k, 1M, 2M:
   `ORCHESTRA_LOCK_TIMEOUT=43200 /home/danliba/bench-runs/gates-eebdf70c/orchestra/bin/run python /home/danliba/bench-runs/gates-eebdf70c/bench/case2.py run --build gpu --layout a --n <N> --release-file /home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz --out-dir /home/danliba/bench-runs/case2/final/head_a_<N> --json-dir /home/danliba/bench-runs/case2/json-final --tag final`
2. HEAD layout (b) 1M probe: the same with `--layout b --n 1000000 --probe --release-file /home/danliba/bench-runs/case2/release/release_layout_b_1000000.npz --out-dir /home/danliba/bench-runs/case2/final/head_b_1000000_probe`.
3. Release files layout (a) 1k and 10k (they do not exist; never overwrite): `... bench/case2.py release --layout a --n <N> --out-dir /home/danliba/bench-runs/case2/release` from the HEAD checkout, BC5's default seed; record sha256.
4. Months layout (a) at 1k and 10k, PRE then HEAD (out dirs .../final/pre_a_<N> and .../final/head_a_<N>, tags `pre` / `final`).
**Record.** Write orchestra/perf/P5-P4-final-ladder.md (new file): environment block (ORCHESTRA.md section 7) of the
HEAD runs; per run: commit, status, ns_per_particle_step_loop, execute_s, wall_total_s, peak_rss_tree_kb, device peak
used − baseline, output bytes, rows, n_deleted, and the lock wait from the "[lock] got machine after N s" line. Then a
table HEAD vs BC8 baseline (section 4 of P5-G5.6: 276.18 / 253.44 / 251.34 ns at 100k / 1M / 2M): ratio baseline/HEAD
(PW8's cumulative factor, a statement, not a gate). Layout (b) probe next to section 5's 315.24. 1k / 10k: PRE vs HEAD.
Do not judge acceptance.
**Files you may write.** orchestra/perf/P5-P4-final-ladder.md; outputs, release and JSON files under
/home/danliba/bench-runs/case2/. Do not commit.
**Tests that must pass.** None (measurement). **Contract sections.** BC1, BC5, BC8, BC12, BC13 (7), PW8, OPEN-85 (c), OPEN-86 note, D-195.
**Rules.** Never wrap case2.py in orchestra/bin/lock.py (the driver takes the machine and gpu locks; an outer lock
deadlocks it). One command per Bash call, no pipes / chaining / python -c. Never kill anything; no progress for 2× the
expected time: report. A refused command or a failed run: stop and report. Keep host memory under 10 GB (one run at a time).
**Attempt budget.** 2 per run. **Dependencies.** Merged eebdf70c (built-in lifetime), f5d23bbf (PW10), a99f3811 (reader fix).
**Out of scope.** Any code change; other codes' ladder points (KELP, WY, stock); the figure re-run; probes pairs.
**Report.** Final message = section 8 report (with the table); saved by the conductor as orchestra/reports/P5-P4-perf-runner.md.
