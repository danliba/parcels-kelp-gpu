# P5-T1z — architect — write D-219 (1)/(2) and D-224 into the contract and RISKS (P5-AUD1 A6, A8, A9, A10)

**Goal.** Contract text only, recording decisions already taken by the human; no number, tolerance or gate changes.
1. D-219 (1): the G4.3 scan (MERGE_SPEC AC / G4.3 row it belongs to; tolerances.yaml / gates.yaml entry of the G4.3
   scan) skips a name only if it resolves to a class or attribute of a module that imported fine; a name that resolves
   to nothing still fails. As implemented in tests/contract/**/_g43lib.py (`_attribute_of_importable_parent`, a19b69e7).
2. D-219 (2): BL10 / tolerances P5b G3.1b cpu_identity (and G4.2d gpu_identity): the warnings raised by run X and run Y
   are recorded and must be equal; exemption: the CK13 restart comparison (X unbroken vs X resumed) does not compare
   warnings, on CPU and GPU (a19b69e7, d298e052; the calls differ).
3. D-224 (2): tolerances.yaml P5b G4.2d gpu_identity quantity: "scenarios BL-A, BL-B, BL-D and BL-E" -> "BL-A, BL-B,
   BL-C, BL-D, BL-E and BL-F", matching BL10's "(CPU and GPU)". (The test-engineer adds the tests, P5-T4t.)
4. RISKS.md (D-224 (1), (6); P5-AUD1 A8, A9, A7): update R-012 with the SK4 findings (no-fix control 0000000299 at
   121.4 MB, pre-B4 main 108.6 MB on 2026-12-04, growth bimodal in fix and no-fix, two ~860 MB anonymous mappings,
   cause open; SK4 cannot tell a leak from noise = known limitation; Phase 5b: growth rate MB/day over days 10-32
   against a no-fix control, one 100-day soak, --tracemalloc option (D-223, D-224); SK4 limit unchanged). New risk:
   built-in lifetime O(rows) row-slot cache rebuild once per call after a retirement if ACTIVE slots remain (P5-B6b
   report, src/parcels/kelp/run/_run.py around l. 1383-1410; within SB1 exception (i); not seen by G4.2d host_work).
Each change carries the usual "(changed 2026-12-12, P5-T1z, reason D-219 / D-224; was: ...)" note.
**Files to read.** orchestra/DECISIONS.md D-219, D-224; orchestra/reports/P5-AUDIT.md (A6-A10); MERGE_SPEC rows BL10,
CK13, the G4.3 scan row; tolerances.yaml P5b; gates.yaml G4.3*, G3.1b, G4.2d; RISKS.md; the test files named above (read only).
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml,
orchestra/contracts/gates.yaml (only if a quantity text lives there), orchestra/RISKS.md. Do not commit.
**Tests that must pass.** None run by you; the conductor re-freezes tests after (contract text is in the tests manifest).
**Attempt budget.** 1 session. **Dependencies.** D-219, D-224. **Out of scope.** Any number, tolerance, gate kind,
test or code; other audit findings.
**Report.** Final message = section 8 report with each change (file:line, before -> after); saved by the conductor as
orchestra/reports/P5-T1z-architect.md.
