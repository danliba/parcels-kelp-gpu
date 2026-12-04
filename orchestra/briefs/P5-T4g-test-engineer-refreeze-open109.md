# P5-T4g — test-engineer — re-freeze tests after OPEN-109 (contract text only)

**Why.** P5-T1o (architect) added OPEN-109 (pending human) and a change-log line to orchestra/contracts/MERGE_SPEC.md
(committed by the conductor). `python3 -I orchestra/bin/verify_manifests.py check` now reports "MANIFEST MISMATCH:
tests: changed orchestra/contracts/MERGE_SPEC.md". No test, number, tolerance or gate changed.
**Goal.** Confirm with `git diff <previous freeze commit> HEAD -- orchestra/contracts tests` that only MERGE_SPEC.md's
OPEN-109 block and change-log line changed; re-freeze with `python3 -I orchestra/bin/verify_manifests.py freeze tests`
(main checkout), then `... check` = manifests OK. Commit tests/MANIFEST (the manifest file the freeze writes) alone.
No test edits; no suite runs needed (no test file changed).
**Files you may write.** the tests manifest via freeze only. **Attempt budget.** 1.
**Report.** Final message = section 8 report (diff summary, freeze output, check output, commit). Saved as
orchestra/reports/P5-T4g-test-engineer.md.
