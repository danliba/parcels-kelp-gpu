# P6-T1e — architect: sync the ORCHESTRA Phase 6 section draft with D-273 / v1.96 (minimal)

Read orchestra/briefs/_phase6.md first.

## Goal
P6-T1d2 reported that the approved section text in orchestra/drafts/ORCHESTRA-phase6-section.md has a sentence that
is no longer exact after D-273 (G6.1 table row, l. ~81: "KELP's rule on F-T"). The human has not run the insert yet.
Make the MINIMAL edits that keep every sentence between `<!-- BEGIN PHASE 6 SECTION -->` and `<!-- END PHASE 6 SECTION -->`
true under D-273 / MERGE_SPEC v1.96 (uncommitted in the main checkout; read it there):
- G6.1 row: the water-only rule (TS2 / TS4) on F-T, with the recorded KELP differences (KD1-KD5) and the coast / bottom
  no-land-value test.
- "v1.82-v1.95" -> "v1.82-v1.96" where it names the Phase 6 rows.
- The OPEN-P6-21 / -22 sentence (l. ~41-43): state the answers (T1' float32; host staging recorded separately, not
  counted against the 150 B device cap; D-273) instead of "the human's choices".
- l. ~26 "F-T temperature sampling from KELP": keep it true (F-T holds KELP's values and the contract's water-only
  values, VG1a).
- Any other sentence inside the markers that D-273 made false (check M1-M7 and D-274): fix minimally; list each.
Add one dated line to the header above the markers (2026-12-17, P6-T1e, reason D-273 / D-274). Do not touch the EDIT 1/2/3
blocks after the END marker unless one became false (then report it, do not edit). Constraints of the insert script
(orchestra/drafts/insert_phase6_section.py; read it): the word "draft" (any case) must not appear between the markers;
the markers must stay exactly as they are.

## Files to read
orchestra/drafts/ORCHESTRA-phase6-section.md; orchestra/drafts/insert_phase6_section.py; DECISIONS D-273, D-274 (last two
entries); orchestra/reports/P6-T1d-architect.md; MERGE_SPEC.md v1.96 change log (~l. 1331) and KD1-KD5, VG1a, VG5a.

## Files you may write
orchestra/drafts/ORCHESTRA-phase6-section.md only.

## Tests / budget / dependencies / out of scope
Conductor re-runs the insert script's dry run on a scratch copy · budget 1, short task · builds on f0dc2973 + uncommitted
v1.96 · out of scope: ORCHESTRA.md itself, the insert script, the contract.

## Report path
Final message; conductor saves orchestra/reports/P6-T1e-architect.md: each sentence changed (old -> new) and why.
