# P5-T1m — architect (opus, high) — AC12 path source and write-time WARNING (D-183); OPEN-105 decided (D-182)

**Goal.** Text edits in orchestra/contracts/MERGE_SPEC.md (and tolerances.yaml / gates.yaml notes where they quote the
changed text), each marked "(added/changed 2026-12-03, P5-T1m, reason D-183 …; was "…")", a change-log line, and
DECISIONS D-184 written by you.
1. **AC12 path source (D-183):** the fork learns each forcing field's file from that field's xarray
   `encoding["source"]` (U, V, and T, S, W if read; plus config.w_file for the FILE W source, as P5-I1b implemented:
   see orchestra/reports/P5-I1b-integration-engineer.md). A field without a source file contributes no entry.
   State how the `forcing` list is formed then (order, de-duplication by realpath as implemented, or say otherwise),
   and what is written when no field has a source (P5-I1b omits the key; then resume gives the existing WARNING).
   If a partial list (some fields with, some without a source) raises a question the human must decide, raise it as
   an OPEN with a recommendation; do not decide it.
2. **Write-time WARNING (D-183 addition):** when a checkpoint is written and a forcing field has no source file, the
   fork logs a WARNING then, naming the field (logger and wording fixed by you, consistent with the existing resume
   WARNING "no forcing identity in checkpoint"). Add a test idea for it in AC12's test column.
3. **AC6 logged frozen-test change:** v1.78 "Frozen-test changes in Phase 5": add that
   tests/contract/runloop/_forcing.py `fieldset_from_files` keeps each field's encoding["source"] after fillna
   (P5-T4f, test-engineer; stub run, freeze-ids runloop if a test is added, re-freeze), and the new write-time WARNING
   test (one test in test_g33b_forcing_identity.py).
4. **OPEN-105:** mark decided (a), approved 2026-12-03, human (D-182).

**Files to read.** MERGE_SPEC v1.34 CK9 / CK11, v1.77 AC6, AC12, v1.78 frozen-test paragraph, OPEN-105; DECISIONS
D-180 .. D-183; orchestra/reports/P5-I1b-integration-engineer.md; tests/contract/runloop/_forcing.py and
test_g33b_forcing_identity.py (read only).
**Files you may write.** MERGE_SPEC.md, tolerances.yaml / gates.yaml (notes only), DECISIONS.md (D-184 only). No
numbers, thresholds, gates, kinds, suites or contract names change.
**Report.** Final message = section 8 report. Saved by the conductor as orchestra/reports/P5-T1m-architect.md.
