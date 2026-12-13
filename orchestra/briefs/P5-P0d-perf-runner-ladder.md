# P5-P0d — perf-runner — four-code ladder on case 2 layout (a) (D-193; report only)

**When.** Only when no gated task needs the machine; the conductor spawns each part in a gap. One run at a time; the
driver takes the locks. Main checkout /home/danliba/parcels-gpu for gpu / kelp / wyatt (code = 4e8eb57e); part C from
the P5-W2 worktree named in its spawn prompt.
**Release files.** Layout (a) at 1k and 10k do not exist yet: `orchestra/bin/run python bench/case2.py release --layout a
--n 1000 --out-dir /home/danliba/bench-runs/case2/release` (and 10000), seed as BC5's default; record sha256. 100k, 1M,
2M exist. Never overwrite an existing JSON: if case2_<build>_a_<N>.json exists, pass `--tag ladder`.
**Part A (priority): KELP and WY.** wyatt (a) 1k, 10k, 100k (skip 100k if P5-P0c already ran it; reuse its JSON);
kelp (a) 1k, 10k, 100k (`--tag month`, the untagged 100k JSON is a 1-day test; reuse P5-P0c's if it exists), 2M
(about 3.5-4 h; host memory: KELP 1M peaked 2.69 GB, check free memory before).
**Part B: our GPU** gpu (a) 1k, 10k (month, BC10 dumps as the driver does).
**Part C (last): stock Parcels** via `--build stock` (P5-W2) at 1k, 10k, 100k, 1M in that order. A run ending with status
error_grid_edge (R-007): record it (position, step) and stop Part C (do not run larger N; do not retry).
Precheck before each part (BC12 style: free -m, df -h /, bytes per row from the earlier runs, time from the rates).
**Record.** Append to orchestra/perf/P5-G5.6-bench-case2.md a section "Four-code ladder, layout (a) (D-193, report
only)" and key `ladder_layout_a` in the .json: per code and N: status, execute_s, wall_total_s, particle-steps and
ns per particle-step on each code's stated basis (fork / WY / stock: released; KELP: N × 2160 all at t = 0), peak RSS
tree, VRAM reserved (GPU codes), output bytes, rows, n_deleted, versions, not_matched_vs_bc1. Labels: "WY GPU
(comparison)" in anything public (D-172). Never part of BC8, BC13, PW8 or any gate.
**Rules.** Read files with the Read tool; Bash only for commands that run; one command per Bash call; no sleep /
polling (background runs, wait for the completion notice); never kill processes; a refused command: stop and report.
Do not commit. **Files you may write.** the two P5-G5.6-bench-case2 files (append); outputs and release files under
/home/danliba/bench-runs/case2/. **Attempt budget.** 2 per run.
**Report.** Final message per part = section 8 report; saved as orchestra/reports/P5-P0d-<part>-perf-runner.md.

**Addendum (conductor, D-195).** These runs fill gaps only; tuning and the soak go first. Part B (our GPU 1k, 10k =
"before tuning") runs FROM the fixed pre-tuning checkout /home/danliba/bench-runs/gates-4e8eb57e (absolute paths to
its orchestra/bin/run and bench/case2.py), whenever it runs, so it stays on 4e8eb57e's code even after tuning merges.
Record its commit. An "after tuning" ladder (1k-2M) is a separate later task.

**Addendum 2 (conductor, after P5-W2).** Part C runs from the P5-W2 worktree (branch worktree-agent-a6888478978d89ae2
@ 17fc9469). The smoke's rate is not usable (fixed costs dominate a 1-day 1k run); the 1k month gives the rate. Before
each larger N: precheck time = 1116·N × the 1k month's ns per released particle-step and memory (1k peaked 5.75 GB
RSS). If a run's estimate exceeds 12 h, or memory would exceed free RAM + swap headroom, STOP and report (the conductor
asks the human). Set --wall-limit-s to 1.5 × the estimate.

**Locking rule (conductor, 2026-12-05; overrides .claude/agents/perf-runner.md line 16 for these drivers).** Do NOT
wrap bench/case2.py, bench/profile_g59.py or bench/soak.py in orchestra/bin/lock.py (machine or gpu): each driver
takes the machine (exclusive) and gpu locks itself, and an outer lock deadlocks it (P5-P1-1 hung 8 h, 2026-12-05).
Call the driver directly with the checkout's own run wrapper. If a run shows no progress for 2× its expected time,
report it; never kill anything.

**Addendum 3 (conductor, 2026-12-13, D-228: Phase 5b start).** State: release files (a) 1k / 10k exist (made by P5-P4;
do not recreate). Part B is DONE (P5-P4: json-final case2_gpu_a_1000_pre/_final, case2_gpu_a_10000_pre/_final): skip
it. Part A remaining: WY (a) 1k, 10k (100k comes from P5-P0c run 1: reuse its JSON); KELP (a) 1k, 10k (`--tag month`
only if an untagged JSON of that N exists), 2M; 100k month from P5-P0c run 4 (reuse). Part C unchanged (W2 worktree
/home/danliba/parcels-gpu/.claude/worktrees/agent-a6888478978d89ae2 @ 17fc9469). After each part, re-run the figure
with the commands in orchestra/briefs/P5-P1f-perf-runner-g56-figure.md; you may write the files that brief lists.

**Addendum 4 (conductor, 2026-12-13, Part C spawn).** Part A done (report orchestra/reports/P5-P0d-A-perf-runner.md).
Part C: stock Parcels (a) 1k, 10k, 100k, 1M from the W2 worktree (addendum 2 rules: 12 h / memory stop; grid-edge stop).
Figure gap (Part A contract issues 3/4): before the final figure re-run, COPY (cp -n, never overwrite, never move or
delete) /home/danliba/bench-runs/case2/json-final/case2_gpu_a_1000_final.json and case2_gpu_a_10000_final.json into
/home/danliba/bench-runs/case2/json/ so the figure plots our GPU's head 1k / 10k. If the figure scripts reject or
mislabel the tagged names, do not change the scripts: report it. Append Part C as section "Four-code ladder, part C:
stock Parcels (D-193, report only)" and key ladder_layout_a_stock in the .json.

**Addendum 5 (conductor, 2026-12-13, Part C attempt 2).** Attempt 1 stopped at its first command: a read of
bench/case2.py with `sed` through Bash was refused by the guard (known false positive on read-only shell commands that
name bench/ paths; infra item waiting for the human). Read files ONLY with the Read tool (absolute paths); use Bash only
for the run commands, free -m, df -h, cp -n and the figure commands. Command form (W = /home/danliba/parcels-gpu/.claude/
worktrees/agent-a6888478978d89ae2), 1k month:
`env -C W W/orchestra/bin/run python bench/case2.py run --build stock --layout a --n 1000 --release-file
/home/danliba/bench-runs/case2/release/release_layout_a_1000.npz --out-dir /home/danliba/bench-runs/case2/stock_a_1000
--json-dir /home/danliba/bench-runs/case2/json` (days default 30; wall limit default 21600 s for 1k; for larger N set
--wall-limit-s to 1.5 x the estimate). Same form for 10k, 100k, 1M with their release file and out-dir stock_a_<N>.
If this command form is refused, stop and report.

**Addendum 6 (conductor, 2026-12-13, Part C re-run after the driver fix).** The stock driver bug (KeyError 'time') is
fixed and merged (P5X-W1, fd871ca8; real-stock-pset test). Part C now runs from the MAIN checkout /home/danliba/parcels-
gpu (the W2 worktree @ 17fc9469 lacks the fix; stock runs in the oracle env and does not use the fork's src/; the D-189
reason for the worktree has passed). Command: `env -C /home/danliba/parcels-gpu orchestra/bin/run python bench/case2.py
run --build stock --layout a --n <N> --release-file /home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz
--out-dir /home/danliba/bench-runs/case2/stock_a_<N>_r2 --json-dir /home/danliba/bench-runs/case2/json --tag r2`
(the failed 1k JSON exists: never overwrite; tag r2 for every N). Fresh attempt budget: 2 per run. Stop rules of
addendum 2 unchanged. Read files only with the Read tool; one simple command per Bash call (no heredocs, pipes, &&, cd).
The perf-runner has no Edit tool: do NOT modify P5-G5.6-bench-case2.md / .json; put the section text
("Four-code ladder, part C: stock Parcels (D-193, report only)") and the JSON key content (ladder_layout_a_stock) in
your final report; the conductor appends them. Then re-run the figure (P5-P1f commands) and view both PNGs.
