# P5-P2a — perf-runner — PW5 change: BC13 pair table + D-196 coastal identity check

**Builds.** B (parent, last accepted) = main 8afbc759, fixed checkout /home/danliba/bench-runs/gates-8afbc759 (src =
4e8eb57e). C (candidate, PW5 per-cell tables) = 33d7b800, fixed checkout /home/danliba/bench-runs/cand-33d7b800.
Use each checkout's own absolute orchestra/bin/run and bench/case2.py path (no cd).
**Read.** MERGE_SPEC BC13 (grep "^| BC13"), PW3 (with the D-196 note), PW8; DECISIONS D-196; the "BC8 re-check"
section of orchestra/perf/P5-G5.6-bench-case2.md (same procedure and table format); bench/README.md identity_case2.py.
**Part A: BC13 pair (1)-(5).**
1. BR4 environment block of B and C from the first probe JSON of each: any difference -> pair VOID, stop and report.
2. Probes layout (a), `--probe`, N = 100,000, 1,000,000, 2,000,000 (release files
   /home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz), 5 repeats each, interleaved B C B C B C B C B C,
   each a new process: `<checkout>/orchestra/bin/run python <checkout>/bench/case2.py run --build gpu --layout a --n <N>
   --probe --release-file <file> --out-dir /home/danliba/bench-runs/case2/pw5/<B|C>_a_<N>_r<k> --json-dir
   /home/danliba/bench-runs/case2/json-pw5 --tag <B|C>_r<k>`. GPU clocks / temperature before each repeat (JSON).
3. Per N: B and C repeat values of execute-loop ns per particle-step (BC13 (4); the field the re-check used; the probe
   loop-time fix of P5-I4 is in both checkouts), medians, ν_B = max(0.02, (max − min) / median over B).
   Also report per N: SB1 host outside kernels per step and mean kernel time per step for B and C (from the JSON).
**Part B: D-196 coastal identity check.** On C:
`/home/danliba/bench-runs/cand-33d7b800/orchestra/bin/run python /home/danliba/bench-runs/cand-33d7b800/bench/case2.py run --build gpu --layout c --n 100000 --days 10 --release-file /home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz --out-dir /home/danliba/bench-runs/identity_ref/cand33d7b800_c_100000_10d --json-dir /home/danliba/bench-runs/identity_ref/json --tag cand33d7b800`
(check the release file's sha256 = 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2 first), then
`/home/danliba/bench-runs/gates-8afbc759/orchestra/bin/run python /home/danliba/bench-runs/gates-8afbc759/bench/identity_case2.py --ref-dir /home/danliba/bench-runs/identity_ref/ref_c_100000_10d --cand-dir /home/danliba/bench-runs/identity_ref/cand33d7b800_c_100000_10d --out /home/danliba/bench-runs/identity_ref/pw5_identity.json`
and report the verdict and per-field counts (exit 0 = identical).
**Write.** Append a section "P5-P2a PW5 pair (BC13) and D-196 identity" to orchestra/perf/P5-G5.6-bench-case2.md and
key `pw5_pair` to its .json (Edit tool for the md; if you have no Edit tool, write the section to
orchestra/perf/P5-P2a-pw5-pair.md instead and say so). State the BC13 (6) inputs; do not judge acceptance (the
conductor applies BC13 (6) with PW3's gates).
**Rules.** Never wrap case2.py in orchestra/bin/lock.py (the driver takes the machine and gpu locks; an outer lock
deadlocks it; overrides your definition's line 16). One command per Bash call, no pipes / chaining / python -c.
Long runs in the background; wait for completion notices; never kill anything; no progress for 2× the expected time:
report. A refused command: stop and report. Do not commit. Attempt budget 2.
**Report.** Final message = section 8 report with the pair table and the identity verdict; saved as
orchestra/reports/P5-P2a-perf-runner.md.
