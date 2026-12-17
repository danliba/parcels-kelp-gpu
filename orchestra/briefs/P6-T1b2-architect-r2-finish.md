# P6-T1b2 — architect: finish the Phase 6 contract r2 (continuation of P6-T1b, same draft, not r3)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Why
P6-T1b stopped at its 120-turn limit without a report (208,752 tokens). Done by it (uncommitted, in the main
checkout; keep it): MERGE_SPEC.md Phase 6 part rewritten as "DRAFT r2 (P6-T1b), CP1 answered (D-270)" incl. v1.94
OPEN table (OPEN-P6-21 and -22 new, open for the human) and v1.95 IF1-IF6; interface stubs in
src/parcels/gpu/bio/interfaces.py, src/parcels/gpu/cuda/bio/interfaces.py (new) and notes in src/parcels/gpu/{cuda,
device,rng}/interfaces.py, src/parcels/kelp/io/interfaces.py. NOT done: items 4, 5 (the yaml side), 7, 8 and the report
of brief orchestra/briefs/P6-T1b-architect-phase6-contract-r2.md. This continuation does only those. The MERGE_SPEC
Phase 6 part (DRAFT r2) is the source of truth: make the other files match it; do not rewrite it (fix only a plain
inconsistency you find, and list it).

## Goal (keep turns low: read the MERGE_SPEC r2 part once, then write)
A. gates.yaml group P6 and its suites entries: update to r2 (G6.10 for the D-270 F5 rule "biology off == current
   build", tolerance abs 0; mark the group "DRAFT r2"; test ids as in MERGE_SPEC v1.93 r2). No existing group touched.
B. tolerances.yaml group P6: match v1.93 r2; mark sun_times abs 120 s, growth_closed_form rel 1e-12, rw_well_mixed rel
   0.07 (+ the naive-scheme negative test) "approved D-270; set before data: never changed to make a result pass"; add the
   G6.10 entry. No existing group touched.
C. orchestra/drafts/ORCHESTRA-phase6-section.md: update the section text for D-270 (OPEN-P6-1 settled: per-step replay,
   whole runs statistical; F5 condition; F4 "set before data"; G6.10 in the gate table; OPEN-P6-21 / -22 open). Keep the
   BEGIN / END markers; the word "DRAFT" must not appear between them. After the END marker, give the three other
   edits as exact text blocks:
     EDIT 1 OLD LINE: (copy exactly) Out of scope, listed explicitly: A-grid, unstructured meshes, biology, Ichthyop source code.
            NEW LINE: ...
     EDIT 2 OLD LINE: (copy exactly the line starting "4. Ichthyop reference runs:") / NEW LINE: ...
     EDIT 3 AFTER PARAGRAPH STARTING: `orchestra/bin/run-oracle <cmd>` / NEW PARAGRAPH: (one sentence: the `ichthyop`
            environment holds Java only and exists to run the Ichthyop jar as a black box; it never imports the fork).
   Each NEW text on a single line (no line breaks inside), so the conductor's script can apply it exactly.
D. orchestra/DECISIONS.md: append D-271 PROPOSED (r2 changes per D-270 item, OPEN-P6-21 / -22 new). Append only.
E. Report (final message), as in the P6-T1b brief's report section.

## Files to read
orchestra/contracts/MERGE_SPEC.md Phase 6 part only (from "## Contract v1 (Phase 6 rows) — DRAFT r2", about l. 5178 to
the end); orchestra/contracts/gates.yaml and tolerances.yaml group P6 (at the end of each); the ORCHESTRA draft;
D-270 in orchestra/DECISIONS.md (about l. 4034-4060); ORCHESTRA.md l. 181, 188, 378 (for the exact old lines).

## Files you may write
orchestra/contracts/gates.yaml, orchestra/contracts/tolerances.yaml (group P6 + their own suites lines only);
orchestra/drafts/ORCHESTRA-phase6-section.md; orchestra/DECISIONS.md (append D-271); MERGE_SPEC.md only for a plain
inconsistency fix (listed in the report). NOT any interfaces.py (stubs are done; src/parcels/kelp/run/interfaces.py
is P6-T1c's, later).

## Tests that must pass
None. The human parses the YAML (D-270 F3).

## Attempt budget
This continuation only. If you approach your turn limit, stop writing and return the report with what is left.

## Dependencies
Uncommitted P6-T1b work in the main checkout (above); main 9d308cae.

## Out of scope
Rewriting r2 rows; new options; deciding OPEN-P6-21 / -22; stubs; tests; golden; ORCHESTRA.md itself.

## Report path
Final message; conductor saves orchestra/reports/P6-T1b-architect.md (covering P6-T1b + P6-T1b2). Include, per D-270
item, the row ids changed (from the MERGE_SPEC r2 text), the F5 rule and G6.10, the temperature-output cost and
OPEN-P6-21 / -22 as questions for the human, the three ORCHESTRA edits, the stub list (from v1.95 IF1-IF6), and what
P6-T1c must add to src/parcels/kelp/run/interfaces.py.
