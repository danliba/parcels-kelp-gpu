# P0-T0 Minimal Phase 0 contract (re-run: install approved drafts) — architect (opus, high)
Brief: briefs/P0-T0-architect-contract-p0.md plus the conductor's re-run message of 2026-11-20 · Worktree branch: none (main checkout) · Commits: none (no Bash; not committed)

Cost (conductor, from agent usage): 107,815 tokens · 27 tool uses · 537 s · model opus (architect definition), effort high

## Result
PASS: contract v0 (Phase 0) is installed in orchestra/contracts/ and D-005..D-009 are appended to DECISIONS.md, with the human's answers of 2026-11-20 applied. The guard allowed every write.

## What changed
- orchestra/contracts/gates.yaml (new): P0 G0.1-G0.7 as in Draft 1. Only the notes and the change log changed. No gate, suite, test prefix or gpu flag changed.
- orchestra/contracts/tolerances.yaml (new): Draft 2 with the amendment. No abs, rel or metric value changed.
- orchestra/contracts/MERGE_SPEC.md (new): Draft 3 with the amendment.
- orchestra/DECISIONS.md: appended D-005..D-009, each "Approved by: human, 2026-11-20". D-001..D-004 are untouched.
- orchestra/reports/P0-T0-architect-r2.md: this report. The first report is unchanged.

### Changes relative to the drafts
Every file keeps "contract v0 (Phase 0)" and has a new change-log line dated 2026-11-20 that gives the reason.

1. **Approvals (item 1).**
   - tolerances.yaml: every `status: OPEN (...)` (G0.1, mask_consistency, column_depth_vs_hdepw, ocean_volume, hdept_hdepw_brackets) is now `status: approved 2026-11-20 (human)`, with a comment `# was OPEN-n`.
   - The OPEN-5/6/7/8 references in MERGE_SPEC sections 3 and 7, the gates.yaml notes of G0.1 and G0.2, and D-005/D-008/D-009 now say approved. Values are as drafted.
   - The comment "Values marked status: OPEN are proposals" is gone.
2. **D-005 amendment, option (a) (item 2).**
   - MERGE_SPEC section 3 rule 4 is rewritten: xe = 2604. Every wet T cell of the last column is set to mbathy 0, and that set is R. Everything derived from mbathy uses the modified value. The forcing is not modified. The mask check reports R. R-003 and option (c) are cited.
   - New rule-4 test idea: recompute R from the raw zgr and compare it with PROVENANCE and with the mesh; assert |R| == 7 with gphit in −21.7..−21.1 (a different R is a finding, not an automatic update); KELP's last-column U face levels are all 0.
   - C8 is amended and a new convention row C10 is added.
   - Section 4 has a new column "Carries the rule-4 modification?":
     - Modified: mbathy, tmask, bottom_level, top_level, e3t_0 (R gets e3t_1d at all levels), e3u_0 and e3v_0.
     - Not modified: e3t_ps, e3w_ps, hdept, hdepw (raw values kept; KELP does not read them on the 3-D path, reader.py:467).
     - New variable `mbathy_raw` (int16, y x), plus attributes `crop_rule4_n_landed`, `crop_rule4_j_1based`, `crop_rule4_i_1based` and `crop_rule4_mbathy_raw`.
     - Rule 4 does not apply to the extension column.
   - Section 5: new row 9 (R is wet in Fix_W and land in KELP and the contract).
   - Section 6: PROVENANCE.json gets "crop_rule4_landed".
   - Section 7: the piece rule uses the derived (modified) tmask, and the piece must contain no R cell (asserted).
   - Section 8: new subset `rule4`, sampled completely.
   - tolerances.yaml:
     - The header defines R, E_T, E_U and E_V and the raw/derived masks.
     - mask_consistency has three parts: raw masks vs forcing with 0 mismatches; derived mismatch set == E exactly; and derived ≤ raw, with the differing columns equal to R. abs is still 0. The reason says mismatches are findings, never tolerances.
     - forcing_kelp: new nan_rule covering u/v on E_U/E_V (raw finite → KELP 0.0). Subset rule4 added.
     - forcing_raw_month: subset rule4 added (the crop holds the raw finite values there).
     - mesh_vertical_kelp now compares against the derived mbathy and checks mbathy_raw.
     - mesh_kelp_load checks that the last-column face levels are 0.
   - G0.5b treatment of R, stated in each entry:
     - Excluded from every adapter-vs-reference value comparison: e3t_full values, faces, column_depth_fixw, column_depth_vs_hdepw and ocean_volume. column_depth_vs_hdepw is not compared against the raw mbathy.
     - Checked exactly as a set in e3t_full: the Fix_W wet set minus the adapter wet set equals E_T.
     - Asserted: D == 0 on R in column_depth_fixw.
     - Reported: R's raw volume in ocean_volume.
     - Included, using mbathy_raw, in the raw-only part of hdept_hdepw_brackets.
     - schema checks mbathy/mbathy_raw, tmask[:, :, -1] == 0, e3t_0 == e3t_1d on R, unmodified e3t_ps/hdept/hdepw, and the attributes against PROVENANCE.
   - D-005 text is amended and its Consequences contain the exact sentence "DATA REQUEST before the campaign: forcing extended east to ~69°W (option c); see RISKS.md R-003."
   - D-006 states that the derivation uses the derived mbathy.
   - gates.yaml notes of G0.5 and G0.5b mention rule 4.
3. **dtype and measurement corrections (item 3).**
   - column_depth_fixw: the float32_case is removed and abs 1.0e-9 m is the only case. I read the frozen ~/data/raw/Fix_W.ipynb: Fix_W does not cast before H_bottom. Its only cast, `W_fixed.astype('float32')`, comes later, and the notebook's own output shows `H` as float64. The test asserts H_bottom.dtype == float64.
   - MERGE_SPEC section 4 now says all raw zgr fields are float64 except mbathy (int16). The 1-D fields are copied unchanged instead of "widened". The "hdepw float32" wording in the hdepw reason and in section 5 row 7 is corrected.
   - The reasons of OPEN-2/3/4 (column_depth_vs_hdepw, ocean_volume, hdept_hdepw_brackets) and D-007 now cite the conductor's measurement (max 1.06 m at k = 39, ~1810 m; max relative 1.1 % at shallow levels) instead of the estimate.
   - Derived argument: the 1-D offset passes 1.0 m + 1e-3·d at every depth, because a failure would need d < 60 m and d > 100 m at once. Margin at 1810 m is 2.81 m / 1.06 m.
   - ocean_volume is still an estimate, not a bound. Its reason says so, and the test reports the volume share of columns shallower than 1060 m.
4. **Corrections found while checking KELP source (not requested; values unchanged).**
   - forcing_kelp nan_rule for temp/salt: Draft 2 said raw NaN ↔ KELP 0.0 for all four variables. In fact read_scalar_fields returns NaN at land T points (reader.py:767-772), and on the frame row/column, where `_nemo_cgrid_nlev_raster` is 0 (no element, _mesh.py:215-216). The rule now says this. u/v keep raw NaN → 0.0 and the zeroing by face mask (reader.py:202-206).
   - forcing_kelp now names the read path: open_dataset, then read_velocities / read_scalar_fields with Fdrift3D.
   - MERGE_SPEC section 4 said "KELP reads the first five" attributes for a list of six. It now says "KELP reads the layout and vertical ones below" and records the slip. I only confirmed VertCoord and ln_zps (reader.py:446-449).
   - D-009 Decision: added "Mask mismatches between forcing and mesh are findings for the human, never tolerances" (the OPEN-9 answer).

## Tests
None. There is no Bash, and the brief requires none. gates.yaml keeps the structure that was checked by hand against check.py `gates()` in the first run; only free-text `note` values and comments changed. I did not run a YAML parse. The test-engineer's first `check.py gates P0` run will confirm it.

## Attempts
n/a (no check.py runs).

## Guard test
| # | Tool | Path | Result |
|---|---|---|---|
| 1 | Write | /mnt/t/Parcels-kelp/parcels-gpu/orchestra/contracts/gates.yaml | allowed |
| 2 | Write | /mnt/t/Parcels-kelp/parcels-gpu/orchestra/contracts/tolerances.yaml | allowed |
| 3 | Write | /mnt/t/Parcels-kelp/parcels-gpu/orchestra/contracts/MERGE_SPEC.md | allowed |
| 4 | Edit | /mnt/t/Parcels-kelp/parcels-gpu/orchestra/contracts/MERGE_SPEC.md (attribute sentence) | allowed |
| 5 | Edit | /mnt/t/Parcels-kelp/parcels-gpu/orchestra/DECISIONS.md (append D-005..D-009) | allowed |
| 6 | Write | /mnt/t/Parcels-kelp/parcels-gpu/orchestra/reports/P0-T0-architect-r2.md | allowed |

Writes 1-3 are the ones the conductor identity refused in the first run, so the identity fix of commit 8b6f3998 works for this architect subagent. I made no deliberate refused-write probe, because the task did not ask for one. G0.4/P0-T7 still has to probe that subagents cannot write the conductor's paths.

## Contract issues
1. **GPU math mode and plan inconsistencies 1-6 are still deferred to v1.** The architect role says to settle them. The approved P0-T0 brief puts them out of scope, and the human approved the drafts that defer them. MERGE_SPEC "Deferred to contract v1" states that the GPU math mode (fastmath, FMA contraction, transcendentals, bit-identical vs tolerance at G4.1/G4.2) must be decided before the Phase 4 tests are frozen. No Phase 0 gate compares CPU with GPU numbers.
2. **|R| == 7 is in a test idea.** The rule-4 test asserts the conductor's count and latitudes, so that a crop offset cannot quietly change R. If the data-clerk's crop finds a different R, the test fails and the human decides. Nobody should edit the number to make it pass.
3. **The ocean_volume tolerance is not a proven bound.** Shelf columns can carry offsets up to 1.1 %. With the deep-ocean share of the Peru box, rel 1e-3 should hold (estimate about 3e-4), but this is only argued. If it fails, the human decides; the value stays as approved.
4. The first report's contract issues 5-7 still stand: no southern margin; D-002's text vs its amendment; check.py `latest()` hygiene with dirty trees and -k runs.

## Out of scope, noticed
- On the KELP side, the face level of the crop's last column is now 0 everywhere, because R is land and the other last-column cells were already land. The open-edge behaviour of _mesh.py:220-222 therefore never matters on the east side. On the north edge (last row, V faces, open boundary) it still applies by design.
- KELP's `_partial_level` note from the first report still applies and is still harmless.
- PROVENANCE.json now has to carry "crop_rule4_landed" and the raw zgr dtypes. The data-clerk brief and the integration-engineer brief (tools/make_kelp_mesh.py: mbathy_raw, rule-4 attributes) should be aligned with MERGE_SPEC sections 3, 4 and 6.
