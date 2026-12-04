# P5-P0-1 case 2 baseline Part 1 — perf-runner — run 1 STOPPED (refusal)
Brief: briefs/P5-P0-perf-runner-case2-baseline.md · Fixed checkout /home/danliba/bench-runs/baseline-425a16e1 @ 425a16e1
Cost: run 1 46,660 tokens, 21 tool uses, 83 s (from the agent's returned usage)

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
