# P5-P0-1 case 2 baseline Part 1 — perf-runner — DONE (run 3; runs 1-2 stopped on refusals)
Brief: briefs/P5-P0-perf-runner-case2-baseline.md · Fixed checkout /home/danliba/bench-runs/baseline-425a16e1 @ 425a16e1
Cost: run 1 46,660 tokens, 21 tool uses, 83 s; run 2 12,803 tokens, 4 tool uses, 12 s; run 3 68,256 tokens, 91 tool uses, 5,173 s (from the agents' returned usage)

## Run 1
- Precondition (b) MET: "P5a.G4.2b PASS on 425a16e1b9 (gates-P5a-425a16e1b9.json, sequence 0000000174)". G4.3a, G4.4a
  FAIL there (AC1/AC3, P5-B1 unmerged; recorded, not the precondition). Checkout clean at 425a16e1b946a7ca.
- BC12 precheck (partial): disk 904 GB free on /; free -g total 9 GiB / avail 8, swap 8 / free 7; RTX 2060 driver
  621.40, 378 MiB used, idle clocks; m31 forcing and mesh present. Output: GPU months ~25.7 GB (100k 0.28, 1M 2.82 each,
  2M 5.64 each), dumps ~0.82 GB, probes ~4.3 GB. Times: 100k 20-80 s, 1M 3.3-13 min, 2M 6.5-26 min per month.
  KELP bytes per row not stated.
- STOPPED: guard refused `orchestra/bin/run-oracle python -c "import kelp,..."` (read-only KELP writer probe, from
  /home/danliba/bench-runs/kelp/1000000): "Permission for this action was denied". Not retried. Recorded in STATUS.
- Slip: `python3 -I orchestra/bin/run bench/case2.py --help` (SyntaxError; nothing ran).
- Nothing run under /home/danliba/bench-runs/case2/.
Conductor: brief addendum (KELP line deferred to Part 3 by reading writers.py; driver's own locks); run 2 spawned.

## Run 2 STOPPED (refusal)
- guard refused a read-only Bash line (ls bench; sed -n bench/README.md; gates JSON read) in the MAIN checkout:
  "perf-runner may not write /home/danliba/parcels-gpu/bench/README.md (rule /(bench|tools)/)". Not retried.
- `orchestra/bin/run python bench/case2.py --help` ran (subcommands release, run, worker). Nothing else ran.
Conductor: addendum 2 (files read with the Read tool, in the fixed checkout; Bash only for commands that run); run 3.

## Run 3 DONE (all commands exit 0, status ok; no refusal; baseline checkout clean after)
Precondition (b): P5a.G4.2b PASS on 425a16e1b9 (gates-P5a-425a16e1b9.json, stream sequence 0000000174).
Precheck: run 1's (KELP line deferred to Part 3).

Release files (/home/danliba/bench-runs/case2/release/, sha256; conductor ran sha256sum for all seven):
a_100000 ad1a1619…c2a8 · a_1000000 70aecef3…07e4 · a_2000000 64f05cfd…14ce · b_1000000 124249f1…1fda ·
b_2000000 82631ed8…9085 · c_1000000 70b6b08f…b8b4 · c_2000000 6f4ab051…f86a (full values in STATUS 2026-12-04).

fork_gpu month runs (bench/case2.py, stop mode, dt 1200 s, 30 daily segments, dumps days 1/10/30;
/home/danliba/bench-runs/case2/gpu_<layout>_<N>/, JSON /home/danliba/bench-runs/case2/json/case2_gpu_<layout>_<N>.json):
| run | ns/particle-step (loop) | execute_s | wall_total_s | peak RSS tree kB |
|---|---|---|---|---|
| a 100k | 276.18 | 79.28 | 127.8 | 5,962,024 |
| a 1M | 253.44 | 299.29 | 373.3 | 6,383,680 |
| a 2M | 251.34 | 571.76 | 724.3 | 6,314,556 |
| b 1M | 258.43 | 302.39 | 418.5 | 6,364,208 |
| b 2M | 260.49 | 596.38 | 746.3 | 6,363,100 |
| c 1M | 195.50 | 240.34 | 359.0 | 6,309,936 |
| c 2M | 193.59 | 454.89 | 629.9 | 6,319,384 |
Device peak (used − baseline): 100k 515.9 MB, 1M 574.6 MB, 2M 637.5 MB; ledger peak 499.1 / 552.0 / 610.7 MB.

BC13 / PW2 probes (day 1, warm-up discarded, new process each; metric ns_per_particle_step_released; the loop metric
is not valid for 1-day probes; JSON case2_gpu_<layout>_<N>_probe_r<k>.json):
| probe | r1..r5 | median | ν |
|---|---|---|---|
| a 100k | 744.10, 687.96, 660.62, 684.53, 696.92 | 684.53 | 0.122 |
| a 1M | 310.80, 305.66, 306.76, 308.12, 296.74 | 306.76 | 0.046 |
| a 2M | 283.44, 287.00, 288.59, 286.28, 290.01 | 287.00 | 0.023 |
| b 1M (one probe, OPEN-85 (c)) | 315.24 | — | — |
Probe device peaks 513.8 / 572.5 / 635.4 MB; host peak RSS tree 6.19-6.33 GB.

Not done: orchestra/perf/P5-G5.6-bench-case2.md / .json (the conductor's spawn prompt wrongly forbade writes in
/home/danliba/parcels-gpu, contradicting the brief). Moved to Part 2, which writes GPU + CPU parts.
