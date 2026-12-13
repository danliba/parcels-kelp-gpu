# P5X-T2 — test-engineer — TM2 test: eps 0.05 + per-run ratio logging; re-freeze (D-234)

**Goal.** Change `tests/contract/gpu/test_g45_launch_time.py::test_tm2_event_time_is_not_above_the_host_cross_check_for_every_timed_launch`
to the contract as amended by P5X-T1 (commit 05029998): for every timed launch event_s <= host_s * (1 + eps), eps read
from tolerances.yaml P4.G4.5 tm2_cross_check `rel` (0.05) the way the other G4.5 tests read their tolerances (no
hard-coded number); and in EVERY run (pass or fail) record_property the maximum event_s / host_s over the timed launches
(`tm2_max_ratio`) and the count of launches with ratio >= 1.0 (`tm2_n_ratio_ge_1`). Keep the test function's name
(gates' expected ids) and every other test unchanged; the failure message names the launches above the bound, the
bound, and the max ratio. Then re-freeze tests/MANIFEST.sha256 (the contract files changed in 05029998 are in the tests
manifest) and confirm `python3 -I orchestra/bin/verify_manifests.py check` reports "manifests OK".

**Read.** MERGE_SPEC.md row TM2 (amended 2026-12-13), tolerances.yaml P4.G4.5 (launch_time, tm2_cross_check), the test
file, tests/contract/gpu/_g45lib.py, _g44lib.py (how tolerances are read), orchestra/DECISIONS.md D-234.

**Files you may write.** tests/contract/gpu/test_g45_launch_time.py (and _g45lib.py only if a helper is needed),
tests/MANIFEST.sha256 (freeze). Report text in your final message (the conductor saves it).

**Tests that must pass.** In scratch mode (ORCHESTRA_RESULTS=/home/danliba/bench-runs/scratch-results-p5x-t2):
`orchestra/bin/run python tests/check.py suite gpu --gpu --task P5X-T2 -k g45` (or the check.py way to select one
file; state the command) — all G4.5 tests pass, and the two record_property values appear in the results JSON (quote
them). The full canonical gate re-run is the conductor's (gates P4 / P5a after your freeze is committed).

**Timing.** Machine time now ≈ 10:30 CET. Rule D-234: no timing runs between 01:30 and 03:00 CET.
**Attempt budget.** 3. **Dependencies.** 05029998 (contract). **Out of scope.** Any other test, the contract, gates.
**Rules.** Python only via orchestra/bin/run; a refused command: stop and report. Final message: section 8 report with
the diff summary, the command, the results path and the two recorded values. Saved as
orchestra/reports/P5X-T2-test-engineer.md. Do not commit.
