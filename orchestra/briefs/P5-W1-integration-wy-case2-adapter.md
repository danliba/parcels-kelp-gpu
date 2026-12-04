# P5-W1 — integration-engineer (sonnet, high) — comparison fork's case 2 adapter (bench/ only; report-only path)

**Why.** MERGE_SPEC v1.78 P5-W1 (orchestra/contracts/MERGE_SPEC.md l. 3935-3939; D-170): P5-P0b runs Wyatt Sieminski's
fork ("WY GPU (comparison)", D-172) on case 2, layout (a), 1M then 2M (2M only if the 1M VRAM peak
`max_memory_reserved` <= 4.5 GB). Today bench/worker.py `run_wyatt_gpu` (l. 224) is case 1 only, and bench/case2.py's
BUILDS has gpu / cpu / kelp.

**Where.** Your OWN worktree from main (head includes P5-I1, P5-I2, P5-I3, P5-B1). Write/Edit only for code (D-180 A);
each command plain, nothing chained, no pipes; Python only via orchestra/bin/run or the WF3 environment as
run_wyatt_gpu already invokes it; never kill processes; a refused command: do not rephrase or split it, stop and report.

**Goal.**
1. `case2.py run --build wyatt` (contender id stays `wyatt_gpu`): reads the BC5 layout (a) release file
   (--release-file, 1M / 2M) and BC1's case 2 settings (Peru crop, M31 records 0-30, 0 -> 2,592,000 s, dt 1200 s,
   output every 14,400 s, stop mode) as far as the fork supports them; launched from the invoking checkout like
   the other builds (P5-I3); machine lock exclusive, then the gpu lock (as P4-P1b, D-147 (1)); wall limit. Reuse
   run_wyatt_gpu's setup (read-only clone /home/danliba/parcels-wyatt at bc714add, WF3 env as approved, D-153; do not
   change the env). Run JSON: the case 2 fields that apply (execute_s, wall_total_s, particle-step denominator
   defined, peak RSS tree, `max_memory_reserved`, output bytes on disk and uncompressed estimate from the fork's writer
   settings, rows, status, environment block, fork_sha, bench commit / dirty); others null, not invented. List every
   BC1 item the fork cannot match (e.g. release over the month, W source, output format) in the JSON and the report.
   No state dumps unless the fork exposes positions and codes cheaply (BC10 is not required for it).
2. A precheck line for P5-P0b (BC12 style): bytes per output row from the fork's writer settings, read not run.
3. WF1 / WF2: no src/ change; no code copied from the fork; nothing from it imported outside the worker process.
4. Tests: a new bench test file: the wyatt build parses; the worker command is under the invoking checkout; the
   2M gate on the VRAM peak is applied as stated. Run `orchestra/bin/run python -m pytest -q -p no:cacheprovider
   bench/` (all bench tests). Smoke: layout (a), N 10,000 (draw into scratch with `case2.py release`), 1 day, outputs
   under /home/danliba/oracle-scratch/p5w1/. Commit.

**Files you may write.** bench/case2.py, bench/worker.py, new bench test file, bench/README.md; scratch
/home/danliba/oracle-scratch/p5w1/. Nothing under src/, tests/, /home/danliba/bench-runs/, /home/danliba/parcels-wyatt.
**Contract sections.** v1.55 WF1-WF3 as extended; BC1, BC5, BC12; D-153, D-170, D-172.
**Tests that must pass.** all bench/ tests; smoke run status ok.
**Attempt budget.** 3 failing runs per signature. **Dependencies.** P5-I3 (8b6bc430). **Out of scope.** the 1M/2M
runs (P5-P0b, perf-runner); any public figure; README of the repo.
**Report.** Final message = section 8 report (branch, commit, tests, smoke JSON summary, unmatched BC1 items,
precheck line). Saved as orchestra/reports/P5-W1-integration-engineer.md. Keep turns low.
