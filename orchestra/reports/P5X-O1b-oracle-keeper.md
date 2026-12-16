# P5X-O1b fixw fixtures rebuilt on the laptop — oracle-keeper (sonnet, medium), attempt 2
Brief: briefs/P5X-O1b-oracle-keeper-fixw-rebuild.md · Worktrees /home/danliba/bench-runs/p5x-o1b/wt-gate-P3 (5c5e1da4),
wt-gate-P4 (667b2634) · Cost: 110,261 tokens, 102 tool uses, 2,137 s (attempt 1: 24,402 tokens, stopped, see -attempt1).
## Result
PASS — F-C2, F-W2, F-B2, F-G2 rebuilt in ~/data/golden/p5x/; every self-check PASS; W at surface (k=0) and floor
(k=nlev) exactly 0.0 for every record of every build (84 + 4 values in /home/danliba/oracle-scratch/p5x/wcheck_*.json;
fork code, common-mode caveat). NOT frozen (human, D-260). systemd-run memory cap worked; peak RSS 5.7 GB.
## F-C2 cpu_ref_fixw (gate-P3, CPU)
All PASS: counts 61 x 10000; checkpoint step 360 (33 members); alive positions finite; C6 line + checkpoint meta fixw;
second-process day-1 rerun bitwise equal; part 7 slots checks. traj sha256 912caae2… and slots d3c5938b… equal P5X-O1;
resume/ck_day5.npz 587bfd0e… vs 312eecc9… in P5X-O1 (agent: embedded metadata; trajectory bitwise equal; members not
diffed). vs F-C (report only): codes identical at 60 times; day-10 horizontal p95 30.1 m, max 1,772.8 m; vertical max
0.493 m (= P5X-O1). Times: part 3 288.8 s, part 7 83.5 s, det 42.1 s.
## F-W2 cpu_wrap_fixw (gate-P4, CPU)
All PASS: per_step selfcheck bitwise equal to old (165 arrays); C6 fixw; release / clock / steps (432, 288); final state
10000 alive; parquet rows 370,000 / 250,000; record order [28,29,30,0,1,2,3] / [11,12,10,9,8]; records_order.json sha
equal to F-W. vs F-W: 0 code differences; max 7.37e-3 deg, 0.18 m (= P5X-O1). Times 26 / 201.7 / 166.9 s.
## F-B2 cpu_boundary_fixw (gate-P4, CPU, 100,000 starts)
All PASS: code pairs sum 100000; outside = exits 18769; 61 times; release sha 452b7d30… = F-B; ids; keys / dtypes; C6
fixw. BC9 counts equal P5X-O1 (1/0 81,231; 3/1 18,768; land 1; N/S/W exits 6,409 / 6,073 / 6,287; partial_bottom_at_t
5,068); 3 final codes differ from F-B (report only). Time 601.2 s.
## F-G2 gpu_ref_fixw (gate-P4, GPU GTX 1060 sm_61, driver 582.78, CUDA 12.9, numba 0.68.1, numba-cuda 0.30.4)
All PASS, GPU stop rule not triggered: day10 run 2 = run 1 bitwise; day10 vs F-C2 horizontal max 1.97e-10 m, vertical
max 3.98e-13 m, 0 code mismatches (P4.G4.1 day10 max 10 m / 1 m); restart i2 = U bitwise; rng: all five files sha256
equal to F-G's (RTX 2060) — conductor verified g1 efe99784… on both; h, u1, u2 bitwise equal to F-R; g1, g2 vs F-R max
rel 4.9e-16 / 4.4e-16 (libdevice; F-G itself differs from F-R the same way; generator's accepted check, as in P5X-O1).
vs F-G (report only): codes identical, max |dlon| 1.41e-2 deg (P5X-O1 1.4e-2). Same as the RTX 2060 build (2.0e-10 m).
## Out of scope, noticed
PROVENANCE.json `commands` strings show the old P5X-O1 worktree path (cosmetic; scripts not edited); repo_git_head
fields show 4868d632 (main at build time). Two detached worktrees left on disk under /home/danliba/bench-runs/p5x-o1b/.
