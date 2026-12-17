# P6-O3b — oracle-keeper: F-T third (last) build after the VG1a precision (P6-T1f, D-275)

Read orchestra/briefs/_phase6.md first. Then orchestra/briefs/P6-O3-oracle-keeper-ft-rebuild.md (the task) and
orchestra/reports/P6-O3-oracle-keeper.md (your two builds) and orchestra/reports/P6-T1f-architect.md.
EVERY Python command goes through orchestra/bin/run or orchestra/bin/run-oracle: never plain python3, never `sed -i`.

## Goal
Build 3 of 3 of F-T into ~/data/staging/p6/temperature_r2/ with oracle/p6/p6_fixture_temperature_r2.py (your script;
edit it with Write / Edit), to MERGE_SPEC VG1a as now worded (uncommitted in the main checkout; P6-T1f changed KD5, VG1a
check (6) and added "Fixture facts from the build"). Two changes only:
1. Check (6) `kelp_differences_recorded` to the new VG1a text: KD5 KELP == the raw value at (k_KELP, j_e, i_e), finite or
   NaN, contract the NaN constant; dry group KELP NaN except finite where the raw value is finite in R. Do not weaken any
   other part of the check.
2. cb_edge: VG1a requires points EXACTLY on the shared element edge (bitwise, as F-E S9). Your builds used the bilinear
   pos() rule, which is not exactly on the segment. Generate cb_edge points the way oracle/fixture_kelp_edge.py S9 does
   (l. ~360-385: one coordinate bitwise a node value, the edge midpoint rule; read it, do not edit it), keep the edge /
   node depth rule (min H over the water elements around it), and add a self-check line (inside edge_node_depth_rule or
   class_recorded, say which) that every cb_edge point lies on its segment by that construction.
Keep everything else (groups, the sub-groups cb_thick_deep / cb_dry_adjacent, counts with and without them, seed, the
release table). Write PROVENANCE.json and PROVENANCE.md (sha256 of every output file, counts, contract v1.96 + P6-T1f, the
differences from builds 1-2). If a self-check still fails: stop and report, classified; do not edit a check to pass.

## Files you may write
oracle/p6/p6_fixture_temperature_r2.py, ~/data/staging/p6/temperature_r2/. Nothing else.

## Tests / budget / dependencies / out of scope
All 8 self-checks PASS · 1 build (your third and last; a failure goes back to the conductor) · main c9f4aa4b + uncommitted
v1.96 / P6-T1f contract · CPU only · out of scope: F-OFF, golden, manifests, tests, other scripts.

## Report path
Final message; conductor saves it into orchestra/reports/P6-O3-oracle-keeper.md (appended as P6-O3b): files, sizes, sha256,
counts per group / class (with and without the extra sub-groups), each self-check, guard exceptions.
