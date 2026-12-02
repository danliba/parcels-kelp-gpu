# P5-T1d — architect — consistency pass and approvals on the Phase 5 contract draft

**Status: READY (2026-12-02).** Human approved this pass at the Phase 5 contract checkpoint (D-162). Work in the main
checkout on the UNCOMMITTED draft (MERGE_SPEC v1.67-v1.78, tolerances.yaml / gates.yaml P5 and P5a blocks, stubs
src/parcels/gpu/backend/interfaces.py and src/parcels/gpu/stream/interfaces.py). Do not commit (the conductor commits).

**Goal.**
A. Three consistency points (from orchestra/reports/P5-T1c-architect.md, "Out of scope, noticed"):
  1. v1.75 GB2 / GB4: state that the reader keeps the RT4 (iii) `read_record_host` lookup (the patch point used by
     DW2's bench/cold_read.py wrapper and by the P4 RT4 / RT6 tests); the GridBackend must not bypass it.
  2. Stale "OPEN-85..OPEN-96" -> "OPEN-85..OPEN-97": MERGE_SPEC status paragraph (~line 100), the v1.65+/change-log
     summary (~line 591), the v1.78 BUILD-split heading (~line 3448), and D-160 in orchestra/DECISIONS.md (~line 2625).
     Grep for any other occurrence.
  3. The extra cold-read run (v1.71 DW2: layout (a) fork_gpu month at 2M) added to v1.78's P5-P1 line and to BC12's
     run count / disk and duration estimate; bench/cold_read.py added to the P5-I1 bench item.
B. Write the human's approvals (D-162) into the contract:
  - OPEN-85..OPEN-97 decided: 85 (c), 86 (a), 87 (c), 88 (a), 89 (a), 90 (a), 91 (c), 92 (a), 93 (a), 94 (a), 95 (a),
    96 (a), 97 (a); status "approved 2026-12-01, human (D-162)". Rows that depended on an OPEN state the chosen option
    as fixed (e.g. BC3 cell-uniform per OPEN-97 (a)).
  - Every "proposed 2026-12-01 (P5-T1b / P5-T1c) ... pending human" marker in MERGE_SPEC, tolerances.yaml, gates.yaml
    and the two new stubs -> approved 2026-12-01 (D-162). Do not touch markers of earlier phases that are still pending
    for other reasons; list any such marker you find in the report.
  - Extensions of approved rows that the approved OPENs trigger (P5-T1b report "Not done" item 3): v1.20 item 3
    (OPEN-88: 100-day soak replaces the 223-day proxy, G5.5 deferred), v1.62 BH7 (OPEN-94: staging reservation
    68 -> 60 B), v1.34 CK9 / CK11 (OPEN-96: full-file sha256 cached per process in the meta), v1.25 C6 (v1.72 AO2 INFO
    line). Add each as a dated extension ("extended 2026-12-01, D-162, was: ...") keeping the old text; no other
    Phase 0-4 change, no tolerance number changed.
  - D-160 and D-161 in DECISIONS.md: "Approved by: human, 2026-12-01 (D-162)".
  - One MERGE_SPEC change-log entry for this pass.

**Files to read.** orchestra/reports/P5-T1b-architect.md, orchestra/reports/P5-T1c-architect.md, orchestra/DECISIONS.md
D-160..D-162, MERGE_SPEC.md (status paragraph ~l.95-105, change log ~l.585-600, v1.20 l.1460, v1.25 l.1607, v1.34
l.1957, v1.62 l.2879, v1.67-v1.78 l.3086-end), the P5 / P5a blocks of tolerances.yaml and gates.yaml, the two new stubs.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml,
orchestra/contracts/gates.yaml (status / note text only in P5 and P5a blocks; no number, threshold, test id or kind
change), src/parcels/gpu/backend/interfaces.py and src/parcels/gpu/stream/interfaces.py (status docstrings only),
orchestra/DECISIONS.md (D-160 / D-161 status lines and the range fix in D-160 only). Nothing else.
**Contract sections.** v1.20, v1.25, v1.34, v1.62, v1.67-v1.78; YAML P5 / P5a.
**Tests that must pass.** None run; YAML must still parse and the stubs must still parse (conductor checks).
**Attempt budget.** One session. **Dependencies.** P5-T1b + P5-T1c draft (uncommitted; snapshot
orchestra/archive/P5-T1c-draft.diff + P5-T1c-stubs/). D-162.
**Out of scope.** New rows, new OPENs, any decision not listed in D-162, any change to Phase 0-4 numbers, tolerances or
gates beyond the four listed extensions. If something else looks wrong: "Out of scope, noticed".
**Report.** Final message: rows changed (ids, one line each), markers flipped (count per file), extensions written,
leftover "pending" markers, out of scope noticed. Saved by the conductor as orchestra/reports/P5-T1d-architect.md.
