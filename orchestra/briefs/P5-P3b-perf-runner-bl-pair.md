# P5-P3b — perf-runner — built-in lifetime: BC13 pair probes, N = 100,000 and 1,000,000 (20 probes)
**Builds.** B = main f5d23bbf (PW10 merged), checkout /home/danliba/bench-runs/gates-f5d23bbf. C = BL candidate,
checkout /home/danliba/bench-runs/bl-cand (lifetime_s stub uncommitted: fork_dirty true is expected).
**Procedure.** Exactly Part A step 2 of orchestra/briefs/P5-P2c-perf-runner-pw10-pair.md, with N = 100,000 and
1,000,000 only: layout (a), --probe, release files /home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz,
5 repeats per build per N, interleaved B C B C B C B C B C, each a new process:
`ORCHESTRA_LOCK_TIMEOUT=43200 <checkout>/orchestra/bin/run python <checkout>/bench/case2.py run --build gpu --layout a --n <N> --probe --release-file <file> --out-dir /home/danliba/bench-runs/case2/bl/<B|C>_a_<N>_r<k> --json-dir /home/danliba/bench-runs/case2/json-bl --tag <B|C>_<N>_r<k>`
**Do not** read the probe JSONs or write any table (the conductor computes it). Never wrap in lock.py; never kill;
one command per Bash call, each in the background, wait for its completion notice; a refused command or failed run:
stop and report. Do not commit.
**Report.** Final message: list of runs done (tag, N, exit status). Saved as orchestra/reports/P5-P3b-perf-runner.md.
