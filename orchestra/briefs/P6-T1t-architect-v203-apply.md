# P6-T1t — architect — apply the v2.03 wording list (P6-T1s; approved by the human, D-315)

## Goal
Apply the edit list of orchestra/reports/P6-T1s-architect.md (sections A, B, C; 45 edits), wording only. The human approved "the wording-only
contract edits (v2.03)" on 2026-12-28, after the merge of tasks 3 and 4 into main (773ecbea).

## Start
Your worktree, at main 773ecbea or later. First check: MERGE_SPEC.md holds the v2.02 section, and tests/contract/biogpu/test_g65_run_path_sun.py
and test_g65_run_path_kz.py exist. If not, stop and report.

## Files to read
This brief, orchestra/briefs/_phase6.md, the P6-T1s report, D-298 and D-307 to D-314 in orchestra/DECISIONS.md, the three contract files.

## Files you may write (in your worktree only)
orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/gates.yaml, orchestra/contracts/tolerances.yaml.

## How
- Exact replacements, in the list's order. An old text that is missing, or occurs another number of times than the list says: leave that
  edit out and report it; do not improvise.
- ONE ADJUSTMENT: the list was written before tasks 3 and 4 were on main. Where a new text says that the two run-path files, or tasks 3 and 4,
  are not merged yet or that G6.5 fails as "missing" for that reason, say instead that they are on main since 773ecbea (D-315). Give each
  text you adjusted, as listed and as applied.
- Replace nothing by a looser reading. No number, tolerance, limit, kind, suite, flag, test path or behaviour changes beyond the list.
- The four "Left out" items of the P6-T1s report stay left out.

## Contract sections / tests
As in the list. After your work the conductor parses both YAML files, compares every number with v2.02 and has the manifest refrozen.

## Attempt budget / dependencies / out of scope
1 attempt. Dependencies: 773ecbea. Out of scope: src/, tests/, stubs, freezes, commits (the conductor commits). A guard refusal means stop
and report; never retry it another way.

## Report path
Final message; the conductor saves it as orchestra/reports/P6-T1t-architect.md. Give: your worktree path, edits applied (count per file),
adjusted texts, edits left out with the reason.
