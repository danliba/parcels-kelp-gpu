# P5-P0c — perf-runner — extra report-only comparison points on case 2 (D-192)

**When.** Only when no gated task needs the machine (the conductor spawns it in a gap). One run at a time; the
driver takes the machine (exclusive) and gpu locks itself. Main checkout /home/danliba/parcels-gpu (cwd), code = main.
**Runs** (release files /home/danliba/bench-runs/case2/release/release_layout_<L>_<N>.npz; json-dir
/home/danliba/bench-runs/case2/json; out-dir /home/danliba/bench-runs/case2/<build>_<L>_<N>), in this order:
1. `orchestra/bin/run python bench/case2.py run --build wyatt --layout a --n 100000 ...` (WY GPU (comparison))
2. wyatt, layout b, 1,000,000   3. wyatt, layout c, 1,000,000
4. `--build kelp --layout a --n 100000`   5. kelp, layout c, 1,000,000 (≈ 1.5-2 h, P5-P0-3's rate)
Precheck first (BC12 style): free -m, df -h /; output estimates from P5-W1 (28 B/row) and P5-P0-3 (53 B/row KELP).
Stop if disk free < 3× the total estimate. Run each in the background and wait for its completion notice.
**Record.** Append to orchestra/perf/P5-G5.6-bench-case2.md a section "Extra comparison points (D-192, report only)"
and key `extra_comparison_points` in the .json: per run status, execute_s, wall_total_s, particle-steps on the basis of
its section (WY: released particle-steps; KELP: N × 2160, all at t = 0), ns per particle-step on that basis, peak RSS
tree, VRAM reserved (WY), output bytes, rows, n_deleted (WY), fork / KELP version, not_matched_vs_bc1; side by side with
fork_gpu at the same layout and N where it exists, stated as not like-for-like. Labels: "WY GPU (comparison)" in
anything public (D-172). Never part of BC8, BC13, PW8 or any acceptance rule.
**Rules.** Read files with the Read tool; Bash only for commands that run; one command per Bash call; no polling with
sleep; never kill processes; a refused command: do not rephrase or split it; stop and report. Do not commit.
**Files you may write.** the two orchestra/perf/P5-G5.6-bench-case2 files (append); outputs under
/home/danliba/bench-runs/case2/. **Attempt budget.** 2 per run.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-P0c-perf-runner.md.

**Addendum (conductor).** case2_kelp_a_100000.json already exists and is a 1-day test (out-dir kelp_a_100000_d1): do
not overwrite it. Run 4 with `--tag month --out-dir /home/danliba/bench-runs/case2/kelp_a_100000_month` (JSON
case2_kelp_a_100000_month.json).

**Locking rule (conductor, 2026-12-05; overrides .claude/agents/perf-runner.md line 16 for these drivers).** Do NOT
wrap bench/case2.py, bench/profile_g59.py or bench/soak.py in orchestra/bin/lock.py (machine or gpu): each driver
takes the machine (exclusive) and gpu locks itself, and an outer lock deadlocks it (P5-P1-1 hung 8 h, 2026-12-05).
Call the driver directly with the checkout's own run wrapper. If a run shows no progress for 2× its expected time,
report it; never kill anything.

**Addendum 3 (conductor, 2026-12-13, D-228: Phase 5b start).** Runs now, first in Phase 5b (no approval needed).
Main checkout code = main at the spawn (record its commit; kelp / wyatt builds do not use the fork's src/). All five
runs still to do (none ran). Release files exist for all five. Precheck at the spawn: 836 GB disk free, ~6 GB RAM
available. Run 5 (KELP (c) 1M) before run 4 is fine only if run 4 fails; keep the order otherwise. After the last run,
re-run the figure with the two commands in orchestra/briefs/P5-P1f-perf-runner-g56-figure.md ("Commands") and you may
also write the files that brief lists (figure files; Figure section only of P5-G5.6-bench-case2.md).
