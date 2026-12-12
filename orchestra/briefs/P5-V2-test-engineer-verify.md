# P5-V2 — test-engineer — Phase 5 VERIFY: the suites not covered by the gate runs (phase loop step 5)

**Goal.** At the phase head 0e61dbeb (src = eebdf70c; tests + G4.2d BL-C/BL-F), run each suite the PW3 / P5b gate runs did not cover, once, one at a time:
data, mesh, conversion, wfield. Already run by the gates (do not re-run; the gate re-run at 0e61dbeb gives new ids, see STATUS): at eebdf70c kelpstep 0000000339, runloop
0000000340, stream 0000000341, harness 0000000342 (76/77; the one failure test_suite_under_limit_warm[data] is the
known pre-existing G0.1[data] timing failure, D-221), output 0000000343, gpu 0000000344.
**Where.** The fixed checkout /home/danliba/bench-runs/gates-0e61dbeb (detached at 0e61dbeb). First check and report
`git -C /home/danliba/bench-runs/gates-0e61dbeb rev-parse HEAD` = 0e61dbeb... and `git -C /home/danliba/bench-runs/gates-0e61dbeb
status --short` (expect empty). Run each suite with the checkout as the working directory, under the memory cap:
`env -C /home/danliba/bench-runs/gates-0e61dbeb systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite <name>`
with `ORCHESTRA_LOCK_TIMEOUT=43200` in front (perf runs hold the machine lock for long stretches; wait, do not retry).
**Files to read.** ORCHESTRA.md section 5 step 5; tests/check.py usage; orchestra/briefs/P4-V1-test-engineer-verify.md
(previous VERIFY, same form). **Contract sections.** gates.yaml rows naming these suites (read only).
**Tests that must pass.** All tests of data, mesh, conversion, wfield. G0.1 timing is not in these suites.
**Part 2: report gate G4.2c (never run so far).** gates.yaml G4.2c / tolerances.yaml P5a G4.2c order_report: one run
each of the gpu and stream suites in reversed collection order, scratch mode, never canonical evidence. Scratch mode by
a separate results directory (the lock dir stays the default, so the machine and gpu locks still apply):
`env -C /home/danliba/bench-runs/gates-0e61dbeb ORCHESTRA_RESULTS=/home/danliba/bench-runs/scratch-results-g42c ORCHESTRA_LOCK_TIMEOUT=43200 systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite gpu --gpu --order reversed`
then the same with `suite stream` (add --gpu if check.py asks for it for that suite). Check the first output line says
"[check] mode: SCRATCH". Compare every test's outcome with the canonical gpu and stream runs at 0e61dbeb (ids given in the spawn prompt; read with a script from ~/.orchestra-results/<suite>/). Write orchestra/perf/P5-G4.2c-order.md: commit,
commands, mode line, per suite passed / failed / skipped in both orders, and every test whose outcome differs (any
difference is a finding for the human, not to be fixed). This file is the one file you may write.
**Report.** Per suite: results file (sequence id), passed / total, skips with reasons, any failure with its message and
an owner guess. If a suite fails, change nothing: report it.
**Files you may write.** orchestra/perf/P5-G4.2c-order.md only (results go via check.py). Do not commit.
**Rules.** One command per Bash call; never kill processes; no `gates`; no test edits; no unlocked pytest (only through
check.py). Keep host memory under 10 GB (one suite at a time). **Attempt budget.** 1 run per suite (a crash: 1 retry).
**Dependencies.** eebdf70c (all P5 merges). **Out of scope.** Suites listed as already run; any edit.
**Report path.** Final message, saved by the conductor as orchestra/reports/P5-V2-test-engineer.md.
