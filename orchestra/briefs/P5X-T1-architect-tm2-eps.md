# P5X-T1 — architect — TM2: independent clocks, epsilon 0.05 (D-234)

**Goal.** Write the human's approved TM2 change (D-234) into the contract. Text and one tolerance entry only; the
human has approved both the sentence and the number (eps = 0.05), so do not change their meaning.
(1) MERGE_SPEC.md row TM2 (G4.5 kernel timing): add, as an amendment note in the row's usual style ("(Amended
2026-12-13, P5X-T1, D-234: ...; was: ...)"), the sentence: "The CUDA-event clock and the host perf_counter clock are
independent; they agree only to a few percent (on the reference machine the event clock typically reads about 5 % slow,
with rare transients to about +2 %). For every timed launch the event time is therefore required to satisfy
event_s <= host_s * (1 + eps), eps = 0.05 (tolerances.yaml P4.G4.5 tm2_cross_check), not event_s <= host_s; host_s is
measured over an interval that encloses the event pair." Update the row's test-idea column accordingly ("for the timed
launches event time <= host cross-check time × (1 + eps)"), and add: the test records, in every run, the maximum
event_s / host_s over the timed launches and the count of launches with ratio >= 1.0 (record_property), D-234 (2).
(2) tolerances.yaml under P4 → G4.5: a new entry `tm2_cross_check` (same key layout as `launch_time`): tests
tests/contract/gpu/test_g45_launch_time.py; quantity: event_s / host_s per timed launch of the GS1 run (TM2); rel 0.05
(bound: ratio <= 1 + rel); abs null; metric "max over timed launches (<= 1 + rel)"; reason citing D-230, D-231, D-234
and the evidence reports orchestra/reports/P5X-1-integration-engineer.md and P5X-1b-integration-engineer.md. Add the
file's change-log line in its usual header style.
(3) The version / change-log line of MERGE_SPEC in its usual style.

**Read.** orchestra/contracts/MERGE_SPEC.md (TM1-TM3, LT1-LT2, the change log at the top), orchestra/contracts/
tolerances.yaml (P4.G4.5 entries and the header change log), orchestra/DECISIONS.md D-230, D-231, D-234,
orchestra/reports/P5X-1b-integration-engineer.md.

**Files you may write.** orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml. Nothing else (not
STATUS, RISKS, gates.yaml — no gate changes; G4.5 stays a P gate with the same tests file).

**Out of scope.** Any other row or number. **Attempt budget.** 1 (+1 on review). **Report.** Final message: section 8
report quoting the exact new text of both edits; saved by the conductor as orchestra/reports/P5X-T1-architect.md.
Do not commit (the conductor commits).
