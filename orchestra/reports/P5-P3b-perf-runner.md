# P5-P3b perf-runner report: built-in lifetime BC13 pair probes (layout a, --probe)

Builds: B = /home/danliba/bench-runs/gates-f5d23bbf (main f5d23bbf), C = /home/danliba/bench-runs/bl-cand (BL candidate; fork_dirty true expected).
Procedure: brief P5-P3b, Part A step 2 of P5-P2c, N = 100000 and 1000000 only, 5 repeats per build per N, order B C B C B C B C B C per N, each a new process, each command run in the background with ORCHESTRA_LOCK_TIMEOUT=43200 and no lock.py wrapper.
JSONs were not read and no table was written.

Runs (tag, N, exit status). All exit status 0 (completion notices):

| # | tag | N | build | exit |
|---|---|---|---|---|
| 1 | B_100000_r1 | 100000 | B | 0 |
| 2 | C_100000_r1 | 100000 | C | 0 |
| 3 | B_100000_r2 | 100000 | B | 0 |
| 4 | C_100000_r2 | 100000 | C | 0 |
| 5 | B_100000_r3 | 100000 | B | 0 |
| 6 | C_100000_r3 | 100000 | C | 0 |
| 7 | B_100000_r4 | 100000 | B | 0 |
| 8 | C_100000_r4 | 100000 | C | 0 |
| 9 | B_100000_r5 | 100000 | B | 0 |
| 10 | C_100000_r5 | 100000 | C | 0 |
| 11 | B_1000000_r1 | 1000000 | B | 0 |
| 12 | C_1000000_r1 | 1000000 | C | 0 |
| 13 | B_1000000_r2 | 1000000 | B | 0 |
| 14 | C_1000000_r2 | 1000000 | C | 0 |
| 15 | B_1000000_r3 | 1000000 | B | 0 |
| 16 | C_1000000_r3 | 1000000 | C | 0 |
| 17 | B_1000000_r4 | 1000000 | B | 0 |
| 18 | C_1000000_r4 | 1000000 | C | 0 |
| 19 | B_1000000_r5 | 1000000 | B | 0 |
| 20 | C_1000000_r5 | 1000000 | C | 0 |

Output dirs: /home/danliba/bench-runs/case2/bl/<B|C>_a_<N>_r<k>; JSON dir: /home/danliba/bench-runs/case2/json-bl.

Not done by this runner: the environment block (ORCHESTRA.md section 7) was not recorded in orchestra/perf/, because no table was written and ORCHESTRA.md was not read in this run. The release-file sha256 and the BR4 environment comparison from P5-P2c Part A step 1 were not part of step 2 and were not run.

Cost: 33,433 tokens, 23 tool uses, 17,958 s (recorded by the conductor).
