# P5-P3a — perf-runner — built-in lifetime: D-196 coastal identity + profiled 32-day soak (D-217 priority 3)
**Builds.** B (parent, last accepted) = main f5d23bbf (PW10 merged), fixed checkout /home/danliba/bench-runs/gates-f5d23bbf.
C (candidate) = /home/danliba/bench-runs/bl-cand (main + P5-B6 51a4ae22 + P5-B6b e628a3cb; the lifetime_s stub is applied
uncommitted, so C's JSON shows fork_dirty true: expected, report it). Use each checkout's own absolute
orchestra/bin/run and bench script paths (no cd). Prefix every command with `ORCHESTRA_LOCK_TIMEOUT=43200 ` (test suites
and gates hold the machine for hours; the drivers wait). Never wrap in lock.py.
**Read.** orchestra/briefs/P5-P2c-perf-runner-pw10-pair.md (Part B procedure), orchestra/perf/P5-PW9-soak-host-profile.md
(the previous profiled soak, same command), MERGE_SPEC BL5, BL9; bench/README.md soak.py section.
**Part 1: D-196 identity (lifetime off).** Check sha256 of
/home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz = 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2, then
`ORCHESTRA_LOCK_TIMEOUT=43200 /home/danliba/bench-runs/bl-cand/orchestra/bin/run python /home/danliba/bench-runs/bl-cand/bench/case2.py run --build gpu --layout c --n 100000 --days 10 --release-file /home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz --out-dir /home/danliba/bench-runs/identity_ref/candbl_c_100000_10d --json-dir /home/danliba/bench-runs/identity_ref/json --tag candbl`
then `/home/danliba/bench-runs/gates-f5d23bbf/orchestra/bin/run python /home/danliba/bench-runs/gates-f5d23bbf/bench/identity_case2.py --ref-dir /home/danliba/bench-runs/identity_ref/ref_c_100000_10d --cand-dir /home/danliba/bench-runs/identity_ref/candbl_c_100000_10d --out /home/danliba/bench-runs/identity_ref/bl_identity.json`
Report verdict and per-field counts (exit 0 = identical).
**Part 2: profiled soak on C, built-in lifetime.** Precheck first:
`ORCHESTRA_LOCK_TIMEOUT=43200 /home/danliba/bench-runs/bl-cand/orchestra/bin/run python /home/danliba/bench-runs/bl-cand/bench/soak.py run --days 32 --profile --precheck-only --out-dir /home/danliba/bench-runs/soak_bl32 --json-dir /home/danliba/bench-runs/soak_json --tag bl32`
(stop and report if it stops on memory), then the same without --precheck-only, in the background (~1-2 h).
Report as P5-P1p did: run status, wall_total_s, execute_s, execute_loop_s, host_s_per_step, peak_rss_tree_kb, flags
sk3/sk4/sk5/late_count, ledger drift, capacity, violations, and the category table (rank, cat, key, time_s, share,
s per step), side by side with P5-P1p's numbers (execute_s 2,024.3; host 0.8785 s/step; user_kernel_round_trip
1,794.9 s). Do not judge; numbers only.
**Write.** orchestra/perf/P5-P3a-bl-identity-soak.md (new file). Do not commit.
**Rules.** One command per Bash call, no pipes / chaining / python -c. Long runs in the background; wait for the
completion notice; never kill anything; a refused command or failed run: stop and report. Attempt budget 2.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-P3a-perf-runner.md.
