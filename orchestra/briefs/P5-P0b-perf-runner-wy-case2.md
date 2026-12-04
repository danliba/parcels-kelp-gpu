# P5-P0b — perf-runner — comparison fork on case 2 (report only; v1.55 WF3 as extended, D-170, D-172)

**When.** Only while no gated task waits on the machine lock (none now). One run at a time.
**Where.** Main checkout /home/danliba/parcels-gpu (head after the P5-W1 merge 50b6f82d or later orchestra-only
commits); read files with the Read tool; Bash only for commands that run; one command per Bash call, no pipes, no
chaining, no poll loops; never kill processes; a refused command: do not rephrase or split it, stop and report.

**Steps.**
1. Precheck (BC12 style): `free -m`, `df -h /`; the output estimate from P5-W1's precheck (28 B/row uncompressed,
   zstd Parquet; upper bound 1M ≈ 5.0 GB, 2M ≈ 10 GB; orchestra/reports/P5-W1-integration-engineer.md). Stop if disk
   free < 3x the estimate.
2. 1M: `orchestra/bin/run python bench/case2.py run --build wyatt --layout a --n 1000000 --release-file
   /home/danliba/bench-runs/case2/release/release_layout_a_1000000.npz --out-dir
   /home/danliba/bench-runs/case2/wyatt_a_1000000 --json-dir /home/danliba/bench-runs/case2/json` (check the exact
   release-file path with `ls /home/danliba/bench-runs/case2/`; the driver takes the locks; 30 days default). Run in
   the background and wait for its completion notice.
3. 2M only if the 1M JSON's worker.vram.max_memory_reserved_bytes <= 4.5e9: the same with --n 2000000, the 2M release
   file, out-dir wyatt_a_2000000, and `--gate-1m-json <the 1M JSON>`.
4. Append a section "Wyatt Sieminski's fork (comparison candidate, not gated)" to
   orchestra/perf/P5-G5.6-bench-case2.md and a key `wyatt_comparison` to orchestra/perf/P5-G5.6-bench-case2.json:
   per run execute_s, wall_total_s, particle_steps_released, ns per released particle-step (execute_s x 1e9 /
   particle_steps_released), peak RSS tree, max_memory_reserved, output bytes, rows, status, fork_sha, bench commit;
   the not_matched_vs_bc1 list; the R-010 / R-011 notes (MERGE_SPEC RISKS / v1.55 WF3); side by side with fork_gpu
   layout (a) at the same N (from the same md, per released particle-step), stated as not like-for-like. Any label is
   "WY GPU (comparison)" (D-172). Report only: never part of BC8, BC13, PW8 or any acceptance rule.
**Files you may write.** the two orchestra/perf files above (append only). **Out of scope.** code, other runs.
**Report.** Final message = section 8 report; saved by the conductor as orchestra/reports/P5-P0b-perf-runner.md.
