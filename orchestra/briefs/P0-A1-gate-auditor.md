# P0-A1 Phase 0 audit, part 1 of 2 — gate-auditor (opus, high)   [D-023]
Goal: part 1 of the independent Phase 0 audit. The full checklist and inputs are in orchestra/briefs/P0-A-gate-auditor.md;
you cover items 1, 2 and 5 only. Part 2 (another session) covers items 3, 4, 6, 7, 8 and the overall verdict.
TURN DISCIPLINE (a previous single audit ran out of turns and lost everything): within your first 3 turns, Write
/mnt/t/Parcels-kelp/parcels-gpu/orchestra/reports/P0-AUDIT.md with a skeleton ("Part 1: items 1, 2, 5 — in progress";
"Part 2: pending"). After finishing each item, Write the file again with that item's findings filled in. Prefer one
Bash script that checks several things over many single commands. Budget about 10 turns per item.
Item 1 — contract compliance on the data: spot-check ~/data/derived/p0 against MERGE_SPEC sections 3, 4, 6, 7 (crop
slice recomputed from raw hgr by rules 1-4, R, schema/attributes, D-016 deepest level, file layout, piece) with your own
read-only script; do not rely on the tests or the reports.
Item 2 — each P0 test can fail and exercises its claim: read tests/contract/{harness,data,mesh}/ and tests/contract/
p0lib.py; look for vacuous passes (empty samples, skipped branches, assertions on the wrong array), and check that every
gates.yaml P0 test prefix matches collected node ids in the VERIFY results
(~/.orchestra-results/{harness,data,mesh}/*7699c04c87-main.json).
Item 5 — independence (R-001): oracle/fixw_mesh.py vs tools/ (shared code or imports?); G0.5 compares against KELP's own
reader and the raw files; mesh tests import neither the fork, kelp nor tools/.
Phase 0 commits: 8b6f3998 (human guard fix), 95a86d0b, 27243989, c187fa5b, 1bee2761, 9be2dd8b (merge P0-T3), 53914fba,
094e95cc, a9bd2157, 5ec7a6c9, 7699c04c, b2b497bf, plus later orchestra-only commits. Diff base 4aa36e2e.
Rules: write only orchestra/reports/P0-AUDIT.md (Write the whole file each time). Read-only Bash otherwise; running
`orchestra/bin/run python tests/check.py ...` is allowed. Do not commit. Severity per issue: blocker / major / minor.
Final message: your part-1 findings and issue list (no overall verdict; part 2 gives it).
