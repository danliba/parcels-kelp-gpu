# P5X-T4 — architect: mark v1.81 approved per the human's answers to Q5X-10 (DRAFT brief — spawn only after Q5X-10)

**Goal.** Fold the human's answers to OPEN-119..OPEN-126 into MERGE_SPEC v1.81, gates.yaml P5c and tolerances.yaml P5c.
Change DRAFT to approved, with the date and the decision id. Where an answer differs from the written recommendation,
rewrite the affected rows (WC*, WD*, PX*, TF*) and the YAML entries. Remove the `options` keys that are no longer needed.
Settle the E-W1 message wording (P5X-T3b report, "also for the human").

**Files to read.** The human's answer (DECISIONS.md, the D-number the conductor gives), the P5X-T3b report, and
MERGE_SPEC v1.81 l. 4830-5003.

**Files you may write.** orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml.

**Contract sections.** v1.81 and the DRAFT pointers listed in the P5X-T3b report.

**Tests that must pass.** None. The conductor checks that the YAML parses.

**Attempt budget.** 1, plus 1 revision.

**Dependencies.** Q5X-10 answered.

**Out of scope.** Anything outside v1.81 and its pointers.

**Report.** orchestra/reports/P5X-T4-architect.md (saved by the conductor).
