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
