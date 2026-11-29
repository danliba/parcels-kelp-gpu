# P4-P0 — perf-runner — N9-1: kelpstep peak RSS rise after P3-B2a (profile, no code change)

**Goal.** Explain why the kelpstep suite's peak RSS rose from 6844 MB at a19d7c4a to 8134 MB at 08e5e565 (8800 MB at
a5fa9f78), contract v1.63 N9 / OPEN-60 (a). Find which test file(s) carry the peak at each commit, and which allocation
sites (Python + native) make up the peak and the difference. Numbers only; propose (do not make) fixes. This is the
first Phase 4 BUILD-stage task; no GPU BUILD task starts before its report.

Known facts (conductor):
- Results records: /home/danliba/.orchestra-results/kelpstep/20261128T214737588815Z-a19d7c4ab8-dirty-main.json
  (peak_rss_mb 6844.0, elapsed_s 618.5) and .../20261129T002953727974Z-08e5e56528-main.json (peak_rss_mb 8133.7,
  elapsed_s 1678.5). Note the elapsed time also grew 2.7x; say why if you can (more tests? the 5 forcing_setup tests
  that failed at a19d7c4a pass at 08e5e565? cold Numba cache?).
- P3-B2a (slots, releases, output, run setup; merged between the two commits) is the suspected cause, not proven.
- Two detached worktrees are ready (created by the conductor; do NOT remove them, removal is the human's):
  /home/danliba/bench-runs/p4p0/wt-a19d7c4a (HEAD a19d7c4a) and /home/danliba/bench-runs/p4p0/wt-08e5e565 (HEAD 08e5e565).
  `orchestra/bin/run` inside each uses that worktree's src/ and its own .numba_cache, and the shared env.
- memray and psutil are installed in the shared env (`orchestra/bin/run python -m memray ...`).
- Host: 11964 MiB RAM, 8 GiB swap (D-105). The machine is otherwise idle; the conductor runs nothing heavy meanwhile.

**Runs** (one at a time; cd into the worktree first, use literal absolute paths; task id P4-P0 on every check.py call):
1. Baseline per commit: in each worktree, `orchestra/bin/run python tests/check.py suite kelpstep --task P4-P0` TWICE
   (first run fills that worktree's Numba cache; second is warm). check.py takes the heavy/machine lock itself: do NOT
   wrap check.py in `lock.py machine --exclusive` (it would deadlock). Record exit code, test counts, peak_rss_mb,
   elapsed_s from the new results JSON (read with grep, not Python `open(`, under ~/.orchestra-results).
2. Per-file peak: in each worktree, run each tests/contract/kelpstep/test_*.py file alone under
   `/usr/bin/time -v orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>` (warm cache) and record
   "Maximum resident set size" and wall time. Table: file x commit, peak MB, delta. (These pytest runs are not gate
   evidence; that is fine.)
3. memray on the file(s) with the largest peak and the largest delta (at most 2 files), at both commits:
   `orchestra/bin/run python -m memray run --native --aggregate -o /home/danliba/bench-runs/p4p0/<commit>-<file>.bin -m pytest -q -p no:cacheprovider <file>`
   (if --aggregate or --native is refused, drop it and say so). Then `memray stats` and
   `memray flamegraph` (high-water mark) / `memray summary`; record the top 15 allocation sites at the high-water mark
   with sizes, at each commit, and name the sites that account for the difference (file:function in src/ or tests/).
   If memray fails, fall back to tracemalloc snapshots (`-X tracemalloc=25` plus a top-statistics dump) and say so.
4. Leak check: for the run-loop code the GPU path will reuse (parcels.kelp.run._run, parcels.kelp.run._io,
   ParticleSet.execute on the KELP path), does memory held after a test finishes keep growing across tests (leak) or is
   it a larger transient peak inside one test? Use memray's `--leaks` flamegraph or the per-test RSS from step 2/3.
   Say clearly: leak / larger transient / larger fixture data / test-side allocation.

**Files to read.** /home/danliba/parcels-gpu/orchestra/briefs/_common.md; MERGE_SPEC.md v1.63 row N9 and v1.37 MP1-MP5
(grep "| N9 |", "| MP"); orchestra/reports/P3-AUDIT.md item 9 (grep N9-1); orchestra/reports/P3-B2a-*.md if present;
src/ and tests/ of both worktrees (read only, to name allocation sites).

**Files you may write.** /home/danliba/bench-runs/p4p0/** (raw outputs, memray .bin/.html, logs);
/home/danliba/parcels-gpu/orchestra/perf/P4-P0-n91-profile.md (one-page result) and .json (the numbers).

**Contract sections.** v1.63 N9; v1.37 MP1-MP5 (memory and locks); OPEN-60 (a).

**Tests that must pass.** None (no code change). Every run is recorded with exit code, peak RSS and the command.

**Attempt budget.** Each step once; a failed step may be retried once with a corrected command, then reported.

**Dependencies.** Phase 4 contract committed (D-104). Worktrees above.

**Out of scope.** Any change to src/, tests/, bench/, orchestra/bin/, the worktrees' files; removing worktrees or
files; the fix itself (a later integration task if a leak in reused run-loop code is found); GPU.

**Addendum R (re-run after the host freeze, 2026-11-29, D-107). Overrides anything above it conflicts with.**
- The first attempt froze the host during step 1 (first cold kelpstep run at a19d7c4a, about 41 %). Its partial output is
  in /home/danliba/bench-runs/p4p0/interrupted-20261129-1329/. Do not use it, do not move it back, start from step 1.
  wt-a19d7c4a now has no .numba_cache (cold). Leave wt-08e5e565 as it is (it never had a cache).
- The host is now 9948 MiB RAM (MemTotal 10,431,340,544 B) + 8 GiB swap, not 11964 MiB. Record `free -m` before and after
  every heavy run (steps 1-3) in your raw log.
- One heavy run at a time, never two at once, never in the background. Run every step 1-3 command (check.py,
  `/usr/bin/time -v ... pytest`, memray) inside a memory cap with this exact prefix:
  `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G <command>`
  e.g. `cd /home/danliba/bench-runs/p4p0/wt-a19d7c4a && systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite kelpstep --task P4-P0`.
  Exit 137 (or "Killed") means the cap was hit. Record it as "CAPPED" with the last sampler line, do not retry with a
  larger cap, and go on to the next run. A peak RSS at or above about 8900 MB is a lower bound: mark it so.
- Memory sampler: before each heavy run, start
  `timeout 14400 stdbuf -oL vmstat -S M -t 15 > /home/danliba/bench-runs/p4p0/vmstat-<commit>-<step>-<n>.log 2>&1 &`
  and stop it after the run with `pkill -f "vmstat -S M -t 15"` (job numbers do not survive between Bash calls). Report the minimum "free" and the maximum
  "swpd" from each log.
- If `free -m` shows "available" below 8500 MiB before a heavy run (something else is using memory), stop and report
  instead of running.

**Addendum S (stop rule, human, D-109).** The cold 08e5e565 peak (8160.5 MB) is within 5 % of a19d7c4a's (8049.3 MB).
Finish the step-1 warm run at 08e5e565, then STOP: do not run steps 2-4. Write the short report: the step-1 table,
"N9-1 closed as a measurement artifact (D-109)", and the vmstat/free minima.

**Report.** Final message (ORCHESTRA section 8 template; conductor saves orchestra/reports/P4-P0-perf-runner.md):
the baseline table (commit, run, tests, peak MB, elapsed s), the per-file table, the top allocation sites at the
high-water mark per commit, the sites behind the rise, the verdict (leak / transient / data / test-side) with
evidence, whether run-loop code the GPU path reuses is involved, and candidate fixes ranked by expected saving.
