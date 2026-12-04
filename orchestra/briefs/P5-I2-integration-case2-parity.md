# P5-I2 — integration-engineer (sonnet, high) — case 2 BC10 parity tool (bench/)

**Why.** P5-P0-2 (perf-runner) cannot compute BC10's GPU vs CPU parity: the case 2 driver (bench/case2.py) writes the
kelp_state dumps (state_day01/10/30.npz) but no command compares them, and the perf-runner writes no scripts.

**Where.** Your OWN worktree, branched from main. Rules of orchestra/briefs/P5-I1-integration-backend-stream-bench.md
and D-180 A hold (Write/Edit only for code; each command plain, nothing chained, no pipes; Python only via
orchestra/bin/run; never kill processes; a refused command: do not rephrase or split it, stop and report it).

**Goal.** A NEW file bench/parity_case2.py (do NOT edit bench/case2.py, bench/worker.py or anything a running benchmark
imports: case 2 CPU runs are in progress from main's tree and must run unchanged code):
1. CLI: `parity_case2.py --gpu-dir <run dir> --cpu-dir <run dir> --out <json> [--md <markdown>]`; reads
   state_day01/10/30.npz of both runs (look at how bench/case2.py writes them: keys lon, lat, z, codes, particle_id).
2. Per day: match by particle_id; particles ALIVE on both (the kelp status code for ALIVE as the fork defines it; name
   the source); h and v separations with MERGE_SPEC v1.58 CR3 (median, p95 via numpy.percentile linear, max) using the
   same h-distance formula as tests/contract/gpu/_gpulib.py's CR3 section (l. ~130; reuse by import if it is importable
   without pytest, else copy it with a comment naming the source); count of bit-identical particles (lon, lat, z equal
   as uint64); code agreement count and the list (or first 20 plus total) of code disagreements by particle_id; counts
   of matched / unmatched ids.
3. Thresholds: read orchestra/contracts/tolerances.yaml P5.G5.6 parity_report (thresholds copied from P4.G4.1 day10;
   l. ~3557) and report each statistic against them (reported only; no pass/fail exit code beyond errors).
4. BC9: copy the two runs' BC9 counts side by side from their run JSONs (worker.bc9) if the paths are given
   (`--gpu-json`, `--cpu-json`).
5. A small pytest file bench/test_parity_case2.py on synthetic npz pairs: identical -> zero separations and all
   bit-identical; one particle moved by a known distance -> that h; a code disagreement listed; unmatched ids counted.
6. Run: `orchestra/bin/run python -m pytest -q -p no:cacheprovider bench/test_parity_case2.py` and
   `... bench/test_release_case2.py`. Then one real smoke on the existing Part 1/2 dirs (read-only):
   --gpu-dir /home/danliba/bench-runs/case2/gpu_a_1000000 --cpu-dir /home/danliba/bench-runs/case2/cpu_a_1000000
   --out /home/danliba/oracle-scratch/p5i2/a_1M.json. Commit.

**Files you may write.** bench/parity_case2.py, bench/test_parity_case2.py, bench/README.md (one usage paragraph);
scratch /home/danliba/oracle-scratch/p5i2/. Nothing under /home/danliba/bench-runs/.
**Merge.** The conductor merges it only after the P5-P0 CPU runs end (main's code stays identical to 425a16e1 while they run).
**Attempt budget.** 3 failing runs per signature. **Report.** Final message = section 8 report (branch, commit, test
results, smoke output summary). Saved as orchestra/reports/P5-I2-integration-engineer.md. Keep turns low.
