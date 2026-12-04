# P5-I3 — integration-engineer (sonnet, high) — case 2 driver: KELP contender; worker from the invoking checkout

**Why.** (1) P5-P0-3 could not run OPEN-86 (a)'s KELP point: bench/case2.py has BUILDS = ("gpu", "cpu") (l. 45), its
run() launches the worker through orchestra/bin/run only (l. 454-458), and the case 2 worker never calls KELP;
bench/worker.py run_kelp (l. ~291) is case 1's. (2) Conductor finding 2026-12-04 (STATUS): case2.py `run` launches the
worker as /home/danliba/parcels-gpu/orchestra/bin/run python /home/danliba/parcels-gpu/bench/case2.py worker (main
checkout) even when invoked from a fixed checkout, while the run JSON records the invoking checkout's commit.

**Where.** Your OWN worktree from main. Rules of orchestra/briefs/P5-I1-integration-backend-stream-bench.md and D-180 A
hold (Write/Edit only; each command plain, nothing chained, no pipes; Python only via orchestra/bin/run or run-oracle;
never kill processes; a refused command: do not rephrase or split it, stop and report it). The baseline fork runs are
finished, so editing bench/case2.py is allowed now (the fixed baseline checkout keeps 425a16e1).

**Goal.**
1. `case2.py run --build kelp`: runs KELP (all cores) for MERGE_SPEC v1.68 BC1's configuration as far as KELP supports
   it (Peru crop, M31 records 0-30, run 0 -> 2,592,000 s, dt 1200 s, RK4 3-D, output every 14,400 s), from the same
   release file (--release-file, layout (a), 1M; OPEN-86 (a)), in the oracle env via orchestra/bin/run-oracle, under
   the same machine lock (exclusive), with a wall limit. Reuse bench/worker.py run_kelp's KELP setup (case 1) where it
   fits; state every BC1 item KELP cannot match (e.g. W source, release over the month, output dtype) in the report.
   Run JSON with the case 2 fields that apply (execute_s, wall_total_s, particle_steps_released (define it), peak RSS
   tree, output bytes on disk and uncompressed estimate, rows, status, environment block, bench commit / dirty);
   fields that do not apply are null, not invented. No state dumps (BC10 excludes KELP).
2. Worker launched from the invoking checkout: run() uses the checkout of the case2.py being run (its own
   orchestra/bin/run / run-oracle and bench/ path), not a hard-coded main path. The recorded bench / fork commit must
   be the commit of the code that actually ran.
3. Tests: extend bench tests (new test file, or test_release_case2.py only if it is the natural place) for: the
   kelp build parses; the worker command path is under the invoking checkout (no /home/danliba/parcels-gpu hard-code
   when invoked from another tree). Run `orchestra/bin/run python -m pytest -q -p no:cacheprovider bench/` (all bench
   tests). Smoke: `--build kelp` at layout (a), N 10,000 (draw a 10k release file into scratch with `case2.py release`),
   1 day if the driver has a days option, else the shortest supported; outputs under /home/danliba/oracle-scratch/p5i3/.
   Commit.

**Files you may write.** bench/case2.py, bench/worker.py (only if needed), new bench test file, bench/README.md;
scratch /home/danliba/oracle-scratch/p5i3/. Nothing under /home/danliba/bench-runs/ or src/.
**Attempt budget.** 3 failing runs per signature. **Report.** Final message = section 8 report (branch, commit, tests,
smoke run JSON summary, BC1 items KELP cannot match). Saved as orchestra/reports/P5-I3-integration-engineer.md.
Keep turns low.
