# P5-P2c2 — perf-runner — finish P5-P2c (7 probes + D-196 identity); no table writing

**State.** P5-P2c hit its 30-turn limit after 23 of 30 probes (outputs in /home/danliba/bench-runs/case2/json-pw10/ and
/home/danliba/bench-runs/case2/pw10/). Everything else in orchestra/briefs/P5-P2c-perf-runner-pw10-pair.md holds.
**Run, in exactly this order, one command per Bash call, each in the background and wait for its completion notice:**
the N = 2,000,000 probes C_r2, B_r3, C_r3, B_r4, C_r4, B_r5, C_r5 (B = /home/danliba/bench-runs/gates-c24cfb8c,
C = /home/danliba/bench-runs/cand-35518f91), each:
`ORCHESTRA_LOCK_TIMEOUT=21600 <checkout>/orchestra/bin/run python <checkout>/bench/case2.py run --build gpu --layout a --n 2000000 --probe --release-file /home/danliba/bench-runs/case2/release/release_layout_a_2000000.npz --out-dir /home/danliba/bench-runs/case2/pw10/<B|C>_a_2000000_r<k> --json-dir /home/danliba/bench-runs/case2/json-pw10 --tag <B|C>_r<k>`
Then Part B of the P5-P2c brief (the layout (c) 10-day run on C into
/home/danliba/bench-runs/identity_ref/cand35518f91_c_100000_10d, then identity_case2.py from gates-c24cfb8c with
--out /home/danliba/bench-runs/identity_ref/pw10_identity.json), both prefixed `ORCHESTRA_LOCK_TIMEOUT=21600 `.
**Do not** read the probe JSONs or write any table (the conductor computes it). Never wrap in lock.py; never kill;
a refused command or a failed run: stop and report.
**Report.** Final message: list of the 7 JSON file names written, the identity command's exit code and its last 20
lines of output. Saved as part of orchestra/reports/P5-P2c-perf-runner.md.
