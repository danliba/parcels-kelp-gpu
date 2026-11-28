# P3-T1g — architect — D-054 clarification of v1.33 SL8 (3)

Goal: v1.33 SL8 (3) says "a freed slot's next particle has an id larger than every id assigned before (SL6), so no
slot ever holds an earlier id again". In the row's own scenario this cannot hold: the queue order (release_step, id)
(SL2) writes the added ids 600-649 (release day 4) before the day-5 ids 500-599, which were assigned earlier, at set
creation (P3-T4a Q1, orchestra/reports/P3-T4a-test-engineer.md). The test asserts the stated consequence instead:
an id never reappears in a slot after leaving it, and no id is held by two slots at once.
Rewrite SL8 (3) so it states a property that holds by SL2/SL6 (ids are never reused, so no slot ever holds an id that
has left a slot, and no id is in two slots), keeping its purpose. Mark the change "2026-11-28, P3-T1g, clarification (D-054)",
add a change-log line, and write a short D-088 entry in DECISIONS.md. If you find this is more than a clarification
(it changes a number, tolerance, gate, or what an implementation must do beyond the corrected statement), do not
write it: report it as a question for the human.
Files to read: MERGE_SPEC.md v1.33 (:1474-1540, SL2, SL6, SL8), the top status lines and the change log (:1-210);
orchestra/reports/P3-T4a-test-engineer.md; DECISIONS D-054, D-086; tests/contract/runloop/test_g31_no_move.py
(read only, how (3) is tested).
Files you may write: orchestra/contracts/MERGE_SPEC.md, orchestra/DECISIONS.md (D-088 only).
Contract sections: v1.33 SL8.
Tests that must pass: none (no Bash).
Attempt budget: one short session.
Dependencies: eaaaa17e.
Out of scope: everything else; tolerances.yaml, gates.yaml, stubs.
Report: final message (conductor saves orchestra/reports/P3-T1g-architect.md): old and new text, file:line, D-088.
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md).
