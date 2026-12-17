# P6-T1f — architect: VG1a / KD5 precision from the F-T rebuild evidence (part of the D-273 M4 correction; not r3)

Read orchestra/briefs/_phase6.md first.

## Goal
The F-T rebuild (orchestra/reports/P6-O3-oracle-keeper.md) found that VG1a's self-check text for KD5 / the dry group is
factually wrong about KELP: the 7 rule-4 columns hold finite raw T only in their upper levels, so KELP (which reads the
raw value at (k, j, i)) returns NaN at 104 of 238 KD5 points. The contract's own value (the failure NaN constant) is
unaffected. Make the minimal factual corrections, as a precision note dated 2026-12-17, P6-T1f, reason P6-O3 evidence
(D-273 M4), with the "was" trail:
1. KD5 row and VG1a check `kelp_differences_recorded`: KELP == the raw value at (k, j, i), finite or NaN; contract = the
   NaN constant. Dry group: KELP NaN except finite where the raw value is finite in R.
2. VG1a group spec: record the two sub-groups the oracle-keeper added because the mesh lacks the cases —
   `cb_thick_deep` (KD2 points in thickened elements anywhere; the mesh has no coastal thickened bottom cell, so the coastal
   KD2 ≥ 100 minimum cannot be met) and `cb_dry_adjacent` (interior points of dry elements sharing a node with a wet
   element, for KD4). State the coastal minimums so they can be met on this mesh without faking cases (e.g. KD2 counted
   over cb_thick_deep, with the coastal shortfall stated), and the four choices where VG1a was silent (R definition,
   edge / node depth = min H over the wet elements around it, cb_edge via the bilinear pos() rule, KD1 / KD2 split by
   exact equality) as fixture facts, plus the release-table format the oracle-keeper used (coastal_bottom_release.npz:
   lon, lat, z, release_time, cls, subgroup, record, t_kelp, t_contract).
3. If tolerances.yaml or gates.yaml text repeats the wrong KD5 sentence, fix it the same way (texts only, no numbers).
No other change. If anything here would change what the FORK must compute, stop and report it instead.

## Files to read / write
Read: orchestra/reports/P6-O3-oracle-keeper.md; MERGE_SPEC.md KD1-KD5 and VG1a (search "| KD5", "| VG1a"); tolerances.yaml
temperature_* entries. Write: orchestra/contracts/MERGE_SPEC.md (Phase 6 part + the v1.96 change-log line, one added
sentence), tolerances.yaml / gates.yaml P6 texts if needed.

## Tests / budget / dependencies / out of scope
None run · budget 1, short · uncommitted v1.96 tree on 45c8ee6b · out of scope: every other row, numbers, OPEN-P6-7.

## Report path
Final message; conductor saves orchestra/reports/P6-T1f-architect.md: each sentence changed (old -> new).
