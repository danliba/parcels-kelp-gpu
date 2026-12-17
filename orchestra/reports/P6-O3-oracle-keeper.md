# P6-O3 F-T rebuild to the water-only rule (VG1a), staging — oracle-keeper (sonnet)
Brief: briefs/P6-O3-oracle-keeper-ft-rebuild.md · Script oracle/p6/p6_fixture_temperature_r2.py (new) · Out ~/data/staging/p6/temperature_r2/

## Result
STOPPED after 2 of 3 builds. 7 of 8 VG1a self-checks PASS. `kelp_differences_recorded` FAILS because VG1a's wording
expects KELP to be finite at every KD5 (rule-4) point. That is false at 104 of 238 KD5 points and at 1 dry-group point
in R: the 7 rule-4 columns (cells j 111-117, i 372) hold finite raw T only in their upper levels, and at k_kelp 14-21 the
raw file is NaN.
KELP == the raw array value bitwise at every KD5 point. The contract value is the NaN constant at every KD5 point.
Proposed wording: "KD5: contract NaN constant; KELP == raw value at (k, j, i), finite or NaN". For the dry group: "KELP
NaN, except finite where the raw value is finite in R".
The check was not edited to pass. PROVENANCE.json says "status: SELF-CHECK FAILED".

## Files (second build)
- temperature_f_t.npz: 1,750,434 B, sha256 4406329326c75bc6…
- coastal_bottom_release.npz: 417,196 B, sha256 699fc0792ccbd4a5…
  Contents: lon, lat, z, release_time 0, cls, subgroup, record 0, t_kelp, t_contract. VG1a gave no format.
- PROVENANCE.json: 14,237 B, sha256 03a49055537a8976…
- PROVENANCE.md: not recorded.
Run: 8.1 s wall, 880 MB peak RSS, CPU only, seed 20131001.

## Counts
13,000 points: the 10,120 base points plus 2,880 coastal_bottom.
- Totals: W 11665, KD1 426, KD2 321, KD3 59, KD4 271, KD5 238, O 20.
- The P6-O2 flaw (KD3 at edge / node points) did not recur: all 1,500 on_edge and node points are W.

## Self-checks
- PASS: class_recorded; kelp_equals_independent_index_expression (0 bit differences); contract_value_rule;
  water_values_finite (0 non-finite of 12,471 points); edge_node_depth_rule; rerun_bitwise.
- PASS: no_land_value. The 1,818,482 land cells were replaced by NaN, +inf, _FillValue 9.96921e36 and 999.0; 0
  differences each time.
- FAIL: kelp_differences_recorded (wording, see above).

## Shortfalls and choices (VG1a silent or not met; nothing faked)
- **KD2 in the coastal group:** no coastal element has a thickened bottom cell. All 1,209 thickened cells are deep ocean,
  nlev 49, none within 5 cells of the coast. cb_thick is empty, so KD2 ≥ 100 in the coastal group is NOT met.
- **Extra sub-groups, not in VG1a:**
  - cb_thick_deep: 300 KD2 points in thickened elements anywhere.
  - cb_dry_adjacent: 200 interior points of dry elements that share a node with a wet element. KD4 would be 13 without it.
  PROVENANCE has counts with and without them.
- **Other minimums met:** KD1 387, KD5 237, W 1686, coastal_bottom total 2,880.
- **Choices where VG1a is silent:**
  - R definition: nlev 0 and finite surface T in both records.
  - Edge / node depth: the minimum H over the wet elements around the edge or node.
  - cb_edge points come from the bilinear pos() rule, so they are not exactly on the segment.
  - KD1 and KD2 are split by exact equality.

## Guard exceptions
None.
Cost: 81,913 tokens, 19 tool uses, 336.9 s (agent usage).

# P6-O3b F-T third (last) build — oracle-keeper (sonnet)
Brief: briefs/P6-O3b-oracle-keeper-ft-third-build.md

## Result
PASS: all 8 VG1a self-checks pass. Staging only; no guard refusals; every command went through orchestra/bin/run-oracle.
1. **Check 6 follows the P6-T1f wording.** KD5: KELP == the raw value bitwise at all 238 points (134 finite, 104 NaN).
   Dry group: R points equal the raw value. Differing values per class: KD1 852, KD2 642, KD3 118, KD5 268; W, KD4 and O 0.
2. **cb_edge points lie exactly on the shared edge (S9 construction).** One coordinate is bitwise a node value, the other
   the midpoint. 775 wet/dry sides were candidates (467 meridian, 308 parallel). The on-segment test inside
   edge_node_depth_rule gives 0 violations on 600 points. The unused fraction draw is kept so the random stream stays
   the same as in build 2.

## Files (~/data/staging/p6/temperature_r2/; the conductor re-hashed them and they match)
- temperature_f_t.npz: 1,750,434 B, 266d803bb67e0ab9…
- coastal_bottom_release.npz: 417,196 B, 37ae70a413f19964…
- PROVENANCE.json: 15,196 B, b9e1cc6e1826021e…
- PROVENANCE.md: 5,282 B, fc95c69f27b44cb8…
KELP commit e72e3b76; seed 20131001; records 0 and 10. Run: 8.5 s wall, 881 MB peak RSS, CPU only. Builds 1-2 were
overwritten in place (same folder); the old P6-O2 temperature/ folder is untouched.

## Counts
- All 13,000 points: W 11671, KD1 426, KD2 321, KD3 59, KD4 265, KD5 238, O 20.
- coastal_bottom without the extra sub-groups: W 1692, KD1 387, KD2 0, KD3 58, KD4 7, KD5 236.
- coastal_bottom with them: KD2 300 (cb_thick_deep), KD4 206 (cb_dry_adjacent).
- Minimums under VG1a: all met. Coastal KD2 shortfall: 0 of 100, stated in PROVENANCE.
- All 1,500 on_edge and node points are W.
- KD3: 59 points, in cb_node 35, cb_rule4 23, below_floor 1.

## Other
The Edit tool was not available, so the script was rewritten in full with Write.
Cost: P6-O3 81,913 tokens, 19 tool uses, 336.9 s; P6-O3b 70,286 tokens, 15 tool uses, 172.8 s (agent usage).
