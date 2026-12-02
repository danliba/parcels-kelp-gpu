# P5-T1e — architect — Phase 5 contract fixes approved in D-163

**Status: READY (2026-12-02).** Human approved (D-163). Work in the main checkout on the committed contract (e93d616a).
Do not commit. Every change carries a dated mark "2026-12-02, P5-T1e, reason D-163" and keeps the old text as "was".
A test-engineer (P5-T2 / P5-T3) works in parallel in tests/ (P4b G1.4b and harness AC4 / AC8 / AC10): do NOT change
those rows or P4b / P5a.G0.1d entries.

**Goal (only these items).**
1. v1.78 "Frozen-test changes in Phase 5": log that once the sort-key column enters BH7's byte table (PW4),
   tests/contract/gpu/test_g44_plan.py::test_bh7_a_plan_with_the_biology_reservation_at_26_bytes_raises_naming_biology
   no longer raises (51 + 60 + 26 = 137 <= 140) and needs a logged frozen-test change (AC6) with its own approval, as
   for bytes_per_slot. State what the test should then check (your proposal, marked as such).
2. Names: v1.72's tolerance table "P5.G5.3 writer_error" -> `writer_error_and_mode` (as tolerances.yaml and the v1.78
   test map); add the missing P5.G5.7 `reference_content` row to v1.68's tolerance table, matching tolerances.yaml.
3. v1.68 BC12: the run count and disk / duration estimate include BC1's 100k layout (a) GPU month (~0.28 GB) and the
   KELP point (OPEN-86 (a)).
4. v1.20 item 3: G5.4 runs 32 days (SK7, OPEN-90 (a)); was 30.
5. gates.yaml P5 block comment: the judged R reports are G5.2, G5.6, G5.8 and G5.9 (comment text only).
6. src/parcels/gpu/backend/interfaces.py: the `read_record_host` field docstring follows GB2 (the field is not called on
   the Phase 5 run path; the reader keeps RT4 (iii)'s per-read lookup of parcels.gpu.device._device.read_record_host,
   which is the patch point). Docstring only; no signature or field change.
7. AC12 and the v1.34 CK11 extension: the forcing identity compares, per forcing file in order, size and whole-file
   sha256; the path (realpath) is recorded for information and is NOT compared, so an unchanged copy resumes. A size or
   sha256 difference raises ValueError naming the file and item. Check CK9's extension and P5a.G3.3b in tolerances.yaml
   (quantity text) follow.
8. v1.70 RW1 and its test idea: the stop-mode backward run day 12 -> 8 builds records in the order [11, 12, 10, 9, 8]
   (recorded in F-W, ~/data/golden/p5/cpu_wrap/backward_day12_to_8/records_order.json); was [12, 11, 10, 9, 8]. Tests
   compare with F-W's recorded order. Check the cycle-run statement against F-W's [28, 29, 30, 0, 1, 2, 3] (FW5 / RT3
   lookahead) and align wording if needed.
9. F-B sequencing (D-163): v1.78 F-B row and BUILD split: P5-T4 writes test_g57_boundary_parity.py to skip (reason
   naming F-B) while ~/data/golden/p5/cpu_boundary/ is absent; P5-I1 ships bench/release_case2.py; P5-O1b
   (oracle-keeper) then builds F-B with the gate-P4 CPU build plus that script (its commit in PROVENANCE); G5.7 is judged
   only with F-B present (a skip at the Phase 5 head is a FAIL of G5.7, state this if the gate rule does not already).
10. One change-log entry in MERGE_SPEC, tolerances.yaml and gates.yaml (each file you touch).

**Files to read.** orchestra/reports/P5-T1d-architect.md, orchestra/reports/P5-O1-oracle-keeper.md, DECISIONS D-162,
D-163; MERGE_SPEC v1.20, v1.34 (CK9 / CK11 extensions), v1.62 BH7, v1.68, v1.70, v1.72, v1.77 AC12, v1.78; the P5 / P5a
blocks of tolerances.yaml and gates.yaml; src/parcels/gpu/backend/interfaces.py; tests/contract/gpu/test_g44_plan.py
(read only).
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml (only the rows above),
src/parcels/gpu/backend/interfaces.py (docstring only), orchestra/DECISIONS.md (one D entry for this pass, "approved
by human 2026-12-02 (D-163)").
**Contract sections.** v1.20, v1.34, v1.68, v1.70, v1.72, v1.77, v1.78; YAML P5 / P5a.
**Tests that must pass.** None run; YAML and the stub must still parse (conductor checks).
**Attempt budget.** One session. **Dependencies.** e93d616a, 837d0713 (F-W recorded order).
**Out of scope.** Any other row; any tolerance number, threshold, test id or gate kind; P4b and P5a.G0.1d; frozen tests.
**Report.** Final message: per item, rows changed (one line each); anything left; out of scope noticed. Saved by the
conductor as orchestra/reports/P5-T1e-architect.md.
