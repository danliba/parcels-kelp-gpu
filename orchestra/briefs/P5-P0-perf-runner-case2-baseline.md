# P5-P0 — perf-runner — case 2 baseline (BC8), in three parts

**Status: READY after P5-I1's merge into main and the conductor's `check.py gates P5a` run on that commit. The
conductor gives the baseline commit, the fixed checkout path and the gates results file in the spawn prompt.**
Main receives no merge that changes src/, bench/ or tests/ until part 3 is done (P5-B1 waits, OPEN-102 (a)).

**Read.** MERGE_SPEC v1.68 BC1-BC13 (grep "^| BC"), v1.78 BUILD split item P5-P0, PW2 (grep "^| PW2 "), OPEN-86
(grep "^| OPEN-86 "); tolerances.yaml P5.G5.6 (all entries: report_contents, parity_report, gain_per_change);
bench/README.md and the case 2 driver bench/case2.py (`--help`), bench/release_case2.py; orchestra/perf/P4-G4.6-bench-case1.md
(format to follow); DECISIONS D-167, D-169, D-175, D-179.

**Where.** The fixed checkout named in the spawn prompt (a detached git worktree at the baseline commit). Run outputs
under /home/danliba/bench-runs/case2/ (one subdirectory per run). Never in the main checkout's tree.

**Part 1 (P5-P0-1): precondition, precheck, GPU runs and probes.**
1. Precondition record (BC8, D-173 (3)): from the conductor's gates P5a results file, write in the report's baseline
   section "precondition (b): P5a.G4.2b PASS on <commit>" with the results file and sequence number. If G4.2b is not
   PASS: STOP and report.
2. BC12 precheck for ALL of P5-P0's runs (12 fork runs + layout (a) GPU 100k + the KELP point + probes): rows, bytes,
   dumps, free disk, host memory, time estimates, as BC12 lists. Disk or memory short: STOP (human checkpoint).
3. Release files (BC5): layouts (a), (b), (c) at 1M and 2M, (a) at 100k, from bench/release_case2.py (seed 20131001
   unless BC5 says otherwise); sha256 of each.
4. fork_gpu month runs (BC1, stop mode, daily segments, BC10 dumps at days 1, 10, 30): (a) 100k, 1M, 2M; (b) 1M, 2M;
   (c) 1M, 2M. BC6 capacity; BC7 fields in every run JSON.
5. BC13 / PW2 probes on the baseline commit: layout (a), 1 day, N = 100k, 1M, 2M, 5 repeats each (BC13 (3)'s count,
   new process each); layout (b) probe at 1M (OPEN-85 (c)). Medians and spread (ν) per N.
Write the GPU parts of orchestra/perf/P5-G5.6-bench-case2.md (+ .json). Hand back.

**Part 2 (P5-P0-2): CPU runs and parity.** fork_cpu month runs (a), (b), (c) at 1M and 2M (≈ 45 min - 4.5 h each),
same dumps and fields. BC10 parity per (layout, N) at days 1, 10, 30 (CR3 separations, code agreement, against
P5.G5.6 parity_report); BC9 counts per layout, build, N, day (from the driver's GB8-based counts). Append to the report.

**Part 3 (P5-P0-3): KELP point (OPEN-86).** KELP all cores, layout (a), 1M, oracle env (orchestra/bin/run-oracle),
its precheck line (bytes per row from KELP's writer settings, stated). Append.

**Rules.** Machine lock exclusive for every benchmark run, then the gpu lock for GPU runs (bench's own locking; check
bench/README.md). One run at a time, under the memory cap. Every duration by time.perf_counter. No code changes, no
scripts written; if the driver lacks something a run needs, STOP and report what is missing (the conductor briefs an
integration task). Never kill processes except via the bench's own wall limit. Python only via orchestra/bin/run
(run-oracle for KELP). A refused command: do not rephrase or split it; stop and report it. Do not commit.
**Files you may write.** orchestra/perf/P5-G5.6-bench-case2.md and .json, orchestra/perf/P5-G5.6/ (run JSONs), outputs
under /home/danliba/bench-runs/case2/.
**Report.** Final message per part: what ran, the headline table (ns / particle-step per layout, build, N; probe medians
and ν; VRAM / host peaks; parity summary), anything stopped or failed. The conductor saves it as
orchestra/reports/P5-P0-<part>-perf-runner.md.

**Addendum 2026-12-04 (conductor, after P5-P0-1 run 1; brief-level, no contract change).**
- Run 1 stopped on a refused `orchestra/bin/run-oracle python -c "import kelp,..."` probe. Do NOT retry that probe in any
  form. The KELP precheck line belongs to Part 3 (the KELP run); Part 1's precheck covers Part 1's runs only, with the
  KELP line written "deferred to Part 3". In Part 3, state KELP's bytes per row by reading KELP's writer source with the
  Read tool (/home/danliba/parcels-gpu/.pixi/envs/oracle/lib/python3*/site-packages/kelp/writers.py and the config
  bench/worker.py run_kelp writes), no Python executed for it; if it cannot be stated that way, write "not stated" and
  the bound (904 GB free) and continue.
- Locking: call `orchestra/bin/run python bench/case2.py run ...` directly; the driver takes the machine (exclusive) and
  gpu locks itself (case2.py l. 454-457). No outer lock.py wrapper (it would self-deadlock).
- Precheck items 1-2 of run 1 stand (report orchestra/reports/P5-P0-1-perf-runner.md); copy them, do not redo them.
- (Addendum 2, after run 2.) Read files ONLY with the Read tool, and read them in the fixed checkout
  (/home/danliba/bench-runs/baseline-425a16e1/bench/README.md, bench/case2.py, ...), never in /home/danliba/parcels-gpu.
  Bash is for commands that run something: `orchestra/bin/run python bench/case2.py <sub> --help` / `... run ...`,
  nvidia-smi, free, df, `git -C /home/danliba/bench-runs/baseline-425a16e1 status --short`. No cat / sed / ls / grep on
  repo paths in Bash (the guard treats bench/ paths in a Bash line as writes). The gates JSON: Read tool.
