# P5X-P4 — perf-runner: fork GPU / CPU setup diagnosis at 100k (D-246)

## Goal
In P5X-P3 step B, the fork GPU's first-call setup (`k3_setup_s`) varied from 13 to 123 s at 100k; in P5X-P1 and in
step A it was about 4 s. Measure where the setup time goes, using the new P5X-I2 flags:
- numba compile time with explicit cache hits and misses;
- CUDA context creation;
- field setup;
- everything else.

Also log the CPU load from other processes during every run. Check whether fork CPU, which ran in the same session,
shares the cause (for example numba recompiling).

You only run and record: no code changes, no verdict on the cause beyond what the numbers show.

## Runs
All runs: layout (a), N = 100,000, release file `/home/danliba/bench-runs/case2/release/release_layout_a_100000.npz`,
src = the after-tuning checkout `/home/danliba/bench-runs/gates-eebdf70c`, driver = main's bench/case2.py (merged at
3e12bbcf). Before every run, pre-read the inputs into the page cache exactly as in P5X-P3 step B (same commands).

Order (7 runs, about 60 min):

| run | build | tag |
|---|---|---|
| 1 | gpu | d1 |
| 2 | gpu | d2 |
| 3 | cpu | d3 |
| 4 | gpu | d4 |
| 5 | gpu | d5 |
| 6 | cpu | d6 |
| 7 | gpu | d7 |

Command, as one Bash call (no `cd`, no pipes):

```
env -C /home/danliba/parcels-gpu /home/danliba/parcels-gpu/orchestra/bin/run python /home/danliba/parcels-gpu/bench/case2.py run --setup-split --load-log --src-repo /home/danliba/bench-runs/gates-eebdf70c --build <gpu|cpu> --layout a --n 100000 --release-file /home/danliba/bench-runs/case2/release/release_layout_a_100000.npz --out-dir /home/danliba/bench-runs/case2/diag/<build>_100000_<tag> --json-dir /home/danliba/bench-runs/case2/json-diag --tag <tag>
```

- The driver takes the locks itself. Never wrap it in lock.py.
- After each run, check that the tagged JSON exists and that `setup_split` and `load` are present. If either is
  missing, stop and report.

### Timing window
No run may start unless it will end before 01:30 CET (gpu about 5 min, cpu about 18 min); 01:30-03:00 is closed. If
the window cuts the sequence, resume at 03:00 with the next run and say so.

### Do not
- Touch the main checkout.
- Commit.
- Edit any file in a repository.

Write files only with the Write tool, and only under `/home/danliba/bench-runs/case2/diag/`.

## Record per run
- `execute_s`, `k3_setup_s`, `wall_total_s`, `import_s`, `fieldset_s`.
- `setup_split` buckets:
  - `numba_compile` s, with total cache hits and misses and the dispatchers that missed (name, misses, self s);
  - `cuda_context` s;
  - `field_setup` s and `field_setup_outermost_incl_s`;
  - `other` s;
  - the cache-file diff: created, rewritten and unchanged counts;
  - NUMBA_CACHE_DIR.
- `load` summary: mean and max other-process CPU, time above 50 % of one core, the top 3 offenders by CPU seconds,
  minimum MemAvailable.
- `free -m` before and after.

## Report
Return the ORCHESTRA section 8 report as your final message. Include:
- a per-run table with the fields above;
- for the gpu runs, which bucket carries the variation of `k3_setup_s`, by how much, and whether it lines up with
  cache misses or with other-process load;
- the same for the 2 cpu runs;
- whether any run recompiled (misses > 0, or cache files created or rewritten), and which dispatchers.

No interpretation beyond the numbers. The conductor saves the report as
`orchestra/reports/P5X-P4-perf-runner.md`.

## Budget
- A run that fails: retry it once, then report.
- Total wall ≤ 1.5 h of running time, excluding the closed window.
