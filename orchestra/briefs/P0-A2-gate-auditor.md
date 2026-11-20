# P0-A2 Phase 0 audit, part 2 of 2 — gate-auditor (opus, high)   [D-023]
Goal: part 2 of the independent Phase 0 audit and the overall verdict. The full checklist and inputs are in
orchestra/briefs/P0-A-gate-auditor.md; you cover items 3, 4, 6, 7 and 8. Part 1 (items 1, 2, 5) is already in
/mnt/t/Parcels-kelp/parcels-gpu/orchestra/reports/P0-AUDIT.md: read it, keep it verbatim, and do not redo it (you may
add a note if you find something that contradicts it).
TURN DISCIPLINE: within your first 3 turns, Write P0-AUDIT.md = part 1 verbatim + "Part 2: items 3, 4, 6, 7, 8 — in
progress". After each item, Write the whole file again with that item filled in. Prefer one Bash script that checks
several things over many single commands. Budget about 6 turns per item; keep the last 4 turns for the verdict.
Item 3 — manifests and edit history: `python3 -I orchestra/bin/verify_manifests.py check`; `git log -p 4aa36e2e..HEAD --
orchestra/contracts tests/MANIFEST.sha256 tests/golden/MANIFEST.sha256`: every change to tolerances.yaml / gates.yaml and
every re-freeze traced to an approved decision (D-001, D-005..D-009, D-011, D-012, D-016, D-018).
Item 4 — tests/check.py evidence hygiene (kexpr/dataset filtering, latest() selection, dirty trees): could
`check.py gates P0` accept stale or partial evidence?
Item 6 — golden provenance and sanity: ~/data/golden/p0/{kelp,parcels,analytic}/PROVENANCE.json (dt 1200 s, output
14400 s, release set D-020/D-021, W convention D-019, deletions D-022); could any file from superseded runs (dt 300 s,
hourly output, old 30-point set) survive under ~/data/golden/p0? Spot-check with your own read-only script.
Item 7 — behaviour that would only fail on real data, on the GPU or over long horizons (notes for later phases).
Item 8 — process deviations, judged not fixed: D-001, D-012, D-014, D-015, D-023, test-engineer maxTurns hit, worktree
base 6befcc70 instead of main (P0-T3), guard heuristic findings (STATUS.md "For v0.4"), P0-V spawned before its brief
was committed.
Verdict: PASS / PASS-WITH-ISSUES (each issue with severity blocker / major / minor) / FAIL, over parts 1 and 2.
Rules: write only orchestra/reports/P0-AUDIT.md (Write the whole file each time). Read-only Bash otherwise; running
`orchestra/bin/run python tests/check.py ...` is allowed. Do not commit.
Final message: the verdict and the combined issue list.
