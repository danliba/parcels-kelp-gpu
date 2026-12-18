# P6-T1g — architect: CP2 answers into the contract (D-276; precision pass approved by the human, not r3)

Read orchestra/briefs/_phase6.md first (guard rule, D-267 exception, D-273 M5 read exception, orchestra/bin/run).

## Goal
Apply the human's checkpoint-2 answers (orchestra/DECISIONS.md D-276) as dated precision notes
("2026-12-17, P6-T1g, reason D-276 Qn", with the "was" trail), MERGE_SPEC v1.97. Texts only. No tolerance NUMBER, gate
kind, suite or gpu flag changes, except the one new report-only entry of item 3. If an item would change what the FORK
computes beyond what D-276 says, stop and report it.
1. **Q1, VG5a / G6.10 F-OFF starting set = (a) + (b):**
   - (a) coastal-adjacent starts (the wet elements sharing an edge or node with a dry-ring element). The ">= 50
     arrivals in the dry ring" requirement is dropped.
   - (b) at least 50 starts released inside dry-ring elements (S7-style, "arrivals at t = 0").
   - The edge-of-domain cases stay as now. The configuration is unchanged.
   - State the release-table and PROVENANCE fields the F-OFF build must record, so the oracle-keeper and the G6.10
     test use one layout. The existing draft test expects n_w10, n_fe, n_arrivals, n_arrivals_in_dry_ring,
     n_s7_in_dry_ring; rename or replace these as needed.
   - State that the ring count uses find_elements on lon / lat. Evidence (orchestra/reports/P6-O4-oracle-keeper.md):
     soa__elem is -1 for every occupied slot.
   - State that the dry-ring starts cover D-274's "beaching cases" reading (answered by Q1).
2. **Q3, RW6:** the fold applies only when the depth is out of range [0, H_e]; for an in-range depth it is the
   identity (bitwise). Align RW3 / DV4 / DV6 wording if they refer to it.
3. **Q4:**
   - Record the rw_well_mixed 0.07 borderline on the curved profile as a known risk (reference ~0.07 at n ~160-180;
     the tests use c_curv 0.025). The number stays unchanged.
   - Add ONE report-only entry in group P6 (gates.yaml + tolerances.yaml; kind R or an explicit "report only, no
     threshold", whichever the existing format supports): the well-mixed test run with the production sub-step rule,
     i.e. host kz_substeps (RW4) with the production c_curv, c_jump and kz_substep_max and the production dt. Its value
     is reported and never gates.
   - No production values for these settings exist yet. Name where the test reads them (e.g. a named run-config
     file), and add the value question to the OPEN-P6 table for the human. Do not pick numbers.
4. **Q5 gaps (texts):**
   - G-2: how the G6.7 permuted rerun keeps particle_id-keyed draws (a slot permutation that keeps the ids), and which
     API does it. Source: orchestra/reports/P6-T2c-test-engineer.md.
   - G-3: which run-path switch enables BioCapture for the G6.7 replay. Source: same report.
   - SN2: sun_table's T-cell coordinates (ConvertedMesh holds no glamt / gphit; say where they come from).
   - SN1: "12 dates" vs F-SUN's first-of-month 2013 dates; make the text match the fixture.
   - RW4:
     - say whether land and negative values count as n_outside_valid;
     - confirm that the K'' definition is read literally.
   - F-KZ: fill value 1.0e20 (vs NEMO 9.96921e36) and the variable names, as fixture facts.
   - T2d readings (orchestra/reports/P6-T2d-test-engineer.md items 3):
     - the NaN-count rows that equal bio_nan_t_steps;
     - a TS4 dry / rule-4 larva released at z = 0 stays ALIVE.

     Confirm or correct each.
   - TS2 / TS4 "raw values finite" phrase (P6-O3 follow-up).
   - IF4 io column "float" (say float32), and the device comments.
   - The v1.96 rows table (add the v1.97 rows).

   The test-engineer's lists are in P6-T2a-test-engineer.md (lines ~29, 68-71), P6-T2c, P6-T2d.
5. Q2 and Q6: no change of meaning. Mark OPEN-P6-7 "neighbours" closed per D-276 Q2 (single water cell). Mark the VG1a
   coastal KD2 shortfall and the two sub-groups as accepted (D-276 Q6).
6. Sync orchestra/drafts/ORCHESTRA-phase6-section.md only where a sentence is now wrong (VG5a / G6.10 description,
   contract version). Keep the insert markers unchanged.

## Files to read
- orchestra/DECISIONS.md D-273 to D-276.
- orchestra/reports/P6-O4-oracle-keeper.md, P6-T2a/T2c/T2d-test-engineer.md, P6-O3-oracle-keeper.md.
- MERGE_SPEC.md Phase 6 part: VG5a, BS14, RW3, RW4, RW6, DV4, DV6, SN1, SN2, TS2, TS4, IF4, the OPEN-P6 table, and the
  change log at l. 1330+.
- gates.yaml / tolerances.yaml group P6.
- The draft tests, read only: tests/contract/biogpu/test_g610_biology_off.py, tests/contract/bio/test_g64_well_mixed.py.

## Files you may write
orchestra/contracts/MERGE_SPEC.md (Phase 6 part + change log), orchestra/contracts/gates.yaml and tolerances.yaml
(group P6 + header comments), orchestra/drafts/ORCHESTRA-phase6-section.md (item 6 only). Interface docstrings only if
a sentence there is now wrong: src/parcels/gpu/bio/interfaces.py, src/parcels/gpu/cuda/bio/interfaces.py (docstrings
only, no names, signatures or behaviour).

## Contract sections
VG5a, BS14, G6.10, RW3/RW4/RW6, DV4/DV6, SN1/SN2, TS2/TS4, KZ (F-KZ facts), IF4, OPEN-P6 table, VG1a status line.

## Tests / budget / dependencies / out of scope
- Tests: none run (the conductor runs the checks).
- Budget: 1 pass, keep it short (stay well under your turn limit; report before you run out).
- Dependencies: main at the D-276 commit (contract v1.96 + D-275 at 882cb7fd).
- Out of scope: any tolerance number, test or golden file, the stubs' names or signatures, Exp A/B, picking
  production values.

## Report path
Final message (the conductor saves it as orchestra/reports/P6-T1g-architect.md). It contains:
- each sentence changed (old -> new);
- the new report-only entry;
- the F-OFF layout (release table + PROVENANCE fields);
- any new OPEN-P6 item.
