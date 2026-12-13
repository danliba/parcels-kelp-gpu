# P5X-P1 — perf-runner — fork GPU case 2 at 100k: repeated runs to explain the whole-run time (D-232 (a), D-235 (2))

**Goal.** The fork GPU's whole-run execute time at layout (a) 100k is odd: 79.28 s at 425a16e1 (P5-P0) vs 183.17 s at
eebdf70c (P5-P4), while the step-loop metric improved (276.18 -> 243.24 ns). Measure the spread with repeated month
runs at both commits, interleaved, and record the parts of the run the driver JSON splits out, so the cause can be
named. Report only (never part of BC8, BC13, PW8 or a gate).

**Runs.** 10 month runs, layout (a), N = 100,000, release file /home/danliba/bench-runs/case2/release/
release_layout_a_100000.npz, alternating B / H: B = /home/danliba/bench-runs/gates-4e8eb57e (pre-tuning, 4e8eb57e),
H = /home/danliba/bench-runs/gates-eebdf70c (after tuning, eebdf70c); B1 H1 B2 H2 ... B5 H5. Each run from its own
checkout with its own run wrapper and driver:
`env -C <checkout> <checkout>/orchestra/bin/run python <checkout>/bench/case2.py run --build gpu --layout a --n 100000
--release-file /home/danliba/bench-runs/case2/release/release_layout_a_100000.npz --out-dir
/home/danliba/bench-runs/case2/rep100k/<B|H><i> --json-dir /home/danliba/bench-runs/case2/json-rep100k --tag rep<B|H><i>`
(the driver takes the machine and gpu locks itself; do NOT wrap it in lock.py). One run at a time, in the background;
wait for each completion notice.

**Record** (per run, from the JSON): commit, status, execute_s, wall_total_s, setup_s, import_s, JIT / compile time
fields, ns_per_particle_step_loop, ns_per_particle_step_released, the driver's per-segment or per-phase timings (every
timing field the JSON has, e.g. execute loop, dumps, output writes, prefetch waits, sb1 host time), lock wait, peak RSS,
device peak, GPU clocks before / after if recorded. Then per commit: median, min, max of each field; which fields
carry the execute_s difference between B and H and the spread within each. Say plainly what you can and cannot name
from the JSON fields (no code reading beyond the JSON field documentation in bench/README.md).

**Timing window.** D-234: no timing runs between 01:30 and 03:00 CET. Before starting each run, check `date`; if the
run (≈ 4-8 min wall) could reach 01:30, stop and report instead.

**Files you may write.** Outputs under /home/danliba/bench-runs/case2/rep100k/ and json-rep100k/; your report text
in the final message (the conductor saves it as orchestra/reports/P5X-P1-perf-runner.md and writes any perf file).
**Rules.** Read files only with the Read tool; ONE simple command per Bash call (no heredocs, pipes, `&&`, `cd`; use
env -C as above); never kill processes; a refused command: stop and report; no commit. **Attempt budget.** 2 per run.
