# P6-T1i — architect: remove the cancelled cubic_spline edits; G6.4b sweep (linear only); F-OFF launch-count precision if approved

Read orchestra/briefs/_phase6.md first.

## Goal
The human cancelled P6-T1h (D-280): there is no cubic_spline in Phase 6, and "linear" stays the only Kz mode. P6-T1h
had already edited the working tree (uncommitted) before the cancellation. Its diff against b823e362 (v1.97) is saved
at the path the conductor gives you in the spawn message.
1. **Remove every P6-T1h addition** from MERGE_SPEC.md, gates.yaml, tolerances.yaml and the bio stubs, so that no
   kz_interp / cubic_spline setting, row, test idea, tolerance entry or OPEN-P6 item remains. Use Edit, guided by the
   diff. Afterwards the files must equal b823e362, except for items 2-4.
2. **D-278, the only part of T1h's goal that stands:**
   - Turn G6.4b (rw_well_mixed_production) into a report-only SWEEP: the well-mixed test (linear Kz) over a small
     set of (c_curv, c_jump, kz_substep_max) settings, reporting the error for each.
   - The sweep values are test settings, not production values. List them where the format allows.
   - It never gates.
   - Close OPEN-P6-23 per D-278: the human chooses the production values once the NEMO Kz file is in.
   - Date the note "2026-12-17, P6-T1i, reason D-278 / D-280", v1.98.
3. **Record D-280's "for later" items** in the Phase 6 notes or OPEN area (one short paragraph, no rows): the later
   smooth Kz interpolation (natural cubic spline, gradient 0 where clipped, water levels only, host coefficients), and
   Ichthyop's different vertical dispersion (local curvature approximation, gradient not zeroed where clipped, all
   levels, no sub-steps) for the comparison report. If T1h's item 5 (the Ichthyop comparison plan of D-277 item 2) is
   useful, keep it with "cubic_spline" removed. Then the fork mode for the mixing-on comparison is "linear". The
   mixing-off comparison comes first.
4. **ONLY IF the spawn message says the human approved it (F1):** BS14 (2) and VG5a (b) compare `_w_record_kernel`
   launch counts as RT8 does: equal up to one trailing lookahead record, per RT3 (l. ~3369) and tolerances.yaml RT8
   "+ <= 1 lookahead record" (~l. 3510). Leave the diagnostic `builds` member out of the rerun bit-identity. Keep the
   other kernel counts exact. Evidence: orchestra/STATUS.md (F-OFF launch-count diagnosis) and P6-O4-oracle-keeper.md
   (P6-O4b).
   - **F2, if approved:** VG5a (c)(4)'s ring list excludes the elements holding S7's ring starts (702 of 711 on this
     mesh).
5. **ORCHESTRA.md:** list in your report the exact old -> new text the human must apply to ORCHESTRA.md for v1.97
   (P6-T1g's draft edits: "v1.82-v1.96" -> the current version, the G6.4b row) and for this pass. Do not write the
   draft file.

## Files you may write
orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml; src/parcels/gpu/bio/interfaces.py and
src/parcels/gpu/cuda/bio/interfaces.py (only to undo T1h edits, if any).

## Tests / budget / dependencies / out of scope
- Tests: none run.
- Budget: 1 pass; report before your turn limit.
- Dependencies: b823e362 + T1h's uncommitted diff.
- Out of scope: any tolerance number, any other row, picking production values.

## Report path
Final message (the conductor saves it as orchestra/reports/P6-T1i-architect.md). It contains: confirmation that every
T1h addition is gone, each sentence changed (old -> new), the sweep entry, the ORCHESTRA.md text, and anything left
undone.
