# P4-I0 — integration-engineer — bench environment block (D-098 (1)) and monotonic timing in bench/ (D-098 (2))

Goal:
1. bench/README.md: replace the outdated machine description with the D-098 values:
   - the line ~60 "MemTotal / SwapTotal (8.09 GB / 2.1 GB)";
   - the heading "## Memory note (machine ~7.9 GB RAM, 2 GB swap)".
   Record: `free -g` Mem 11 GiB, Swap 3 GiB; MemTotal 12,545,265,664 B, SwapTotal 3,221,225,472 B (WSL settings final,
   human 2026-11-29).
   - Keep the old 1k measurements, labelled as measured on the earlier ~7.9 GB / 2 GB host (P2b).
   - Mark the 1M/2M estimates there as made for the old host.
   - Do not invent new measurements.
2. bench/bench.py and bench/worker.py: every duration and interval uses a monotonic clock. Use `time.perf_counter()` for
   durations (import_s, setup_s, execute_s, wall totals, worker_wall_s). If a cross-process interval is needed, use
   `time.monotonic()`; it is system-wide on Linux.
   - A wall-clock value may stay only as a label (e.g. a UTC start stamp field), named so (e.g. `started_utc`), and
     never subtracted.
   - Keep the JSON field names and meanings. Add one field `clock: "perf_counter"` to the env block, so old and new
     results can be told apart.
   - Document the rule in bench/README.md (one short paragraph citing D-098 and the WSL clock steps found in audit A7-2).
3. Check with `grep -n "time\.time\|datetime\.now" bench/`: the only remaining hits are labels.

Smoke check: run the bench driver's existing smallest case only if the README documents one that finishes in under
2 minutes. Run it under `orchestra/bin/lock.py machine --exclusive` as the README says. Otherwise do a dry import check
(`orchestra/bin/run python -c "import bench.bench"` or the equivalent).

Files to read: orchestra/briefs/_common.md; DECISIONS D-098; bench/README.md, bench/bench.py, bench/worker.py.
Files you may write: bench/README.md, bench/bench.py, bench/worker.py.
Contract sections: none. This is the benchmark harness; ORCHESTRA section 7 "Benchmark" says what every table records.
Tests that must pass: none in a contract suite (bench/ has no contract suite). The conductor runs `verify_manifests.py
branch` and `check` before merging.
Attempt budget: 3 runs. Dependencies: 55abb189 on main.
Out of scope:
- new env-block fields for the GPU (driver, CUDA, numba-cuda, GPU name, VRAM, JIT split): the Phase 4 contract (P4-T1)
  defines them;
- fork_gpu;
- tests/, orchestra/.
Report: final message, ORCHESTRA section 8 template, with branch and commit. Commit on the worktree branch, with no
Co-Authored-By trailers. Literal absolute paths.
