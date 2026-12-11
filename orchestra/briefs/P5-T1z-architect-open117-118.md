# P5-T1z — architect — record OPEN-117 (a) with its condition, OPEN-118 (c) (D-216)
**Goal.** In MERGE_SPEC v1.80: mark OPEN-117 resolved (a) and OPEN-118 resolved (c), dated, reason D-216. Write the
human's condition into RL7: the fork's Device.reset / Context.reset wrappers change nothing except refusing a close
while a reader thread is alive or stuck (they call ensure_reader_threads_stopped() first and, if it raises, propagate
the RuntimeError without resetting; otherwise behave exactly as before, AC3 / G4.4a unchanged); the wrappers' docstring
must say so. Add to T1 / T3 (or a new test idea) a check that the wrappers' behaviour without a reader thread is
unchanged. Update the header status line and change log. If the stub diff
orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff needs a change, write the new full diff into your
report (do not edit interfaces.py).
**Files to read.** MERGE_SPEC v1.80 (end of file), v1.77 AC3, RT4, CX5; DECISIONS D-213 to D-216; src/parcels/gpu/cuda/_context.py.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, gates.yaml (only if a test row changes).
**Out of scope.** Tolerances, code, tests. **Report.** orchestra/reports/P5-T1y-architect.md, appended section "P5-T1z".
