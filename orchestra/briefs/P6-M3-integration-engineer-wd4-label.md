# P6-M3 — integration-engineer: WD4 label in the bench README (D-266 m3)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
P5X-AUDIT m3: MERGE_SPEC WD4 (~l. 5000) requires one label line, wherever the uncorrected-W benchmark results are
quoted: **"a first view on uncorrected W (continuity + residual), not official (D-250, D-251)"** (exact text). Add
it to bench/README.md at the case 2 results (~l. 109), the G5.8 soak section (~l. 124) and the G5.9 profile section
(~l. 176), and anywhere else in that file that quotes those results. Do not change any number or other text. The
conductor labels the orchestra/perf reports itself.

## Files to read
bench/README.md; orchestra/contracts/MERGE_SPEC.md WD4 row (~5000); orchestra/reports/P5X-AUDIT.md (m3).

## Files you may write
bench/README.md only (in your worktree; commit on your branch).

## Contract sections
WD4.

## Tests that must pass
None specific (documentation). The conductor runs `verify_manifests.py branch` (must touch bench/ only) before merging.

## Attempt budget
1.

## Dependencies
main (gate-P5X f323902c and later).

## Out of scope
Any number, driver or other file. Anything noticed: "Out of scope, noticed".

## Report path
Final message (task report, section 8 template); conductor saves orchestra/reports/P6-M3-integration-engineer.md.
Include branch name and commit hash, and the lines added (line numbers).
