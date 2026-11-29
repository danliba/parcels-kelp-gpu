# P4-I0 — integration-engineer — bench env block (D-098 (1)) and monotonic timing (D-098 (2)) (saved by the conductor)

Status: DONE. Branch worktree-agent-a517f8985ce786731, commit 4ee5eaa3, base f48fe017.
Files: bench/README.md, bench/bench.py, bench/worker.py.

- README:
  - The MemTotal/SwapTotal line records D-098 (free -g Mem 11 GiB / Swap 3 GiB; 12,545,265,664 B / 3,221,225,472 B; WSL
    settings final). The old 8.09 / 2.1 GB is kept as the P2b host.
  - The memory note is retitled for the P2b host. The 1k numbers are labelled as measured there, and the 1M/2M
    estimates are marked as made for the old host.
  - New paragraph "Timing clock (D-098)".
- Timing:
  - Every duration uses time.perf_counter (import_s, setup_s, execute_s, wall_total_s, worker_wall_s).
  - worker_start is now a time.monotonic stamp, never subtracted.
  - New label started_utc (UTC ISO).
  - The env block has a new field clock: "perf_counter". Other field names are unchanged.
- Remaining wall-clock uses: worker.py:110 started_utc (a label) and README prose only.
- No bench run: the README has no case under 2 minutes. py_compile and bench.py --help passed.

Conductor checks:
- verify_manifests branch: 3 files, 0 outside engineering paths.
- Diff reviewed: worker_start is not subtracted anywhere.
- Merged tree: py_compile OK, bench.py --help OK, manifests OK.
- No contract suite covers bench/.

Cost: 21,681 tokens, 13 tool uses, 47 s.
