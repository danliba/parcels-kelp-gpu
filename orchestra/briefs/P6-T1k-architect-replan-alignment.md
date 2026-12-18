# P6-T1k — architect: align the Phase 6 contract with the Milestone 1/2 re-plan and the per-merge suite policy (D-281, D-286 T1)

Read orchestra/briefs/_phase6.md first (incl. the D-285 MISMATCH RULE).

## Goal
The human approved one short wording pass (D-286 T1), dated "2026-12-18, P6-T1k, reason D-281 / D-286", with "was"
trails, within MERGE_SPEC v1.98 (amend its change log; call it v1.98a if a new label is needed, otherwise keep v1.98).
Texts only. No tolerance number, gate, kind, suite or gpu flag change, and no stub change.
1. **Re-plan (D-281):**
   - VG10 (and any row stating the BUILD order B1..B7 / "one task merged before the next starts"): Milestone 1 =
     finish CP2, then tasks 1+2 merged together, then task 3, then an October 2013 prototype with Exp B only (release
     polygon 14–18.5°S, 100–150 nm offshore, 0–50 m, 20k larvae per day, vertical mixing off); Exp A waits until the
     human has defined it. Milestone 2 = task 4 (random walk), task 5 (Wc everywhere), the recruitment script, the
     Ichthyop comparison, then gate P6.
   - "Exp A/B" in VG7 / VG8 / G6.7 / G6.8 texts: Exp B in Milestone 1, Exp A once defined. The Exp B values above are
     run settings of the prototype, not contract numbers, so write them as "the human's Exp B settings (D-281)" and do
     not copy the numbers into equation rows.
2. **Suite policy (D-281):**
   - Each merge runs only the suites the task touches; all suites run once, at gate P6.
   - Rewrite "every existing P2-P5c gate PASSes unchanged at every Phase 6 merge", VG5a / gates.yaml G6.10 "at every
     BUILD merge / in the merge set of every Phase 6 BUILD task" and the BS14 test idea accordingly.
   - G6.10 counts as touched by every task that changes the run path or the kernels (conductor's recommendation,
     approved D-286).
   - No test or tolerance changes; only when the tests run.
3. **D-286 T2-T5:**
   - T2: VG5a (f) `ring_count_method` is a top-level PROVENANCE.json key.
   - T3: name the G6.4b driver tests/contract/bio/scripts/g64b_sweep.py (VG4 / test map).
   - T4: VG5a (d) "≥ 1 OUTSIDE per open edge where F-E has a case" means S, N and W each ≥ 1 on this fixture.
   - T5: no contract change (a test-side check).
4. Anything else you find that contradicts D-281: do not change it; list it in your report as a question (D-285).

## Files to read
- orchestra/DECISIONS.md D-281, D-285, D-286.
- MERGE_SPEC.md Phase 6 part: VG5a, VG7, VG8, VG10, BS14, G6.7, G6.8, the test map, the v1.98 section, and the
  strings "every Phase 6 merge", "BUILD merge", "Exp A/B".
- gates.yaml / tolerances.yaml group P6.
- orchestra/reports/P6-T1i-architect.md ("Left for the conductor").

## Files you may write
orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml (texts / comments only).

## Tests / budget / dependencies / out of scope
- Tests: none run.
- Budget: 1 short pass.
- Dependencies: main 80393581.
- Out of scope: numbers, stubs, tests, ORCHESTRA.md (it already carries the re-plan via the human's command).

## Report path
Final message (the conductor saves it as orchestra/reports/P6-T1k-architect.md): each sentence changed (old -> new)
and any questions.
