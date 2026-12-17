# P6-T1f KD5 / VG1a precision from the F-T rebuild evidence — architect (opus)
Brief: briefs/P6-T1f-architect-vg1a-precision.md · Files: MERGE_SPEC.md, tolerances.yaml (uncommitted with v1.96)

## Result
DONE. The changes are texts only: no number changed and nothing the fork computes changed (KD5's contract value is still
the NaN constant; TS2 and TS4 are untouched). Every change is marked "2026-12-17, P6-T1f, reason P6-O3 evidence (D-273
M4)" with the old text kept as "was". gates.yaml is unchanged.
1. KD5 Case: "raw T finite only in the column's upper levels, NaN below".
2. KD5 KELP: "reads the raw value at (k, j_e, i_e), finite or NaN: a land value either way" (104 of 238 NaN).
3. VG1a check (6): KD5 is now "KELP == raw value, finite or NaN; contract the NaN constant". Dry group: "KELP NaN
   except finite where the raw value is finite in R".
4. VG1a gains a "Fixture facts from the build" note:
   - the coastal KD2 shortfall (0 points);
   - the sub-groups cb_thick_deep and cb_dry_adjacent;
   - the minimums restated: KD2 counted over cb_thick_deep, KD4 including cb_dry_adjacent, counts recorded with and
     without the two sub-groups;
   - the four choices where VG1a was silent;
   - the release-table format.
5. One sentence added to the v1.96 change log.
6. tolerances.yaml temperature_land: "finite there in the column's upper levels only".
7. One entry added to the tolerances.yaml change log.

## For the conductor
- TS2 and TS4 carry the same imprecise phrase ("raw values finite"). These are texts only, outside this brief, and are
  left for the next architect follow-up.
- cb_edge: VG1a still requires points exactly on the segment (as F-E S9), but the built points come from the bilinear
  pos() rule. The architect recorded this as a fact and did not relax the spec. Conductor: the spec stands, and the
  third build (P6-O3b) puts the cb_edge points exactly on the segment.
- The v1.96 "rows changed" table does not list this pass; only the change-log sentence does.
- Proposed DECISIONS text: recorded as D-275 by the conductor.

## Guard
No refusals.
Cost: 55,013 tokens, 23 tool uses, 103.6 s (agent usage).
