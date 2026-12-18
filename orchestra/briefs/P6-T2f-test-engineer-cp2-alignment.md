# P6-T2f — test-engineer: align the Phase 6 draft tests to MERGE_SPEC v1.98 (CP2 answers), NOT frozen

Read orchestra/briefs/_phase6.md first (guard rule and exceptions; orchestra/bin/run only; never plain python3, never
`sed -i`, no heredoc scripts; edit with Write / Edit). If the guard refuses something, stop that item, log it, and go
on with the rest.

## Goal
Align the draft tests in tests/contract/bio/ and tests/contract/biogpu/ (committed b4780e69, not frozen) to v1.98:
P6-T1g (D-276 / D-279), plus P6-T1i (D-280 / D-281) and P6-T1j (D-282). Each change must be the contract's text,
not a choice of yours; anything unclear goes in the report as a question.
1. **G6.10** (test_g610_biology_off.py, _bglib.py), per VG5a (c)(3)-(4), (d) and (f):
   - the release.npz / PROVENANCE.json layout and keys (the key map is in orchestra/reports/P6-T1g-architect.md);
   - ring counts with CPU find_elements on lon / lat, never soa__elem;
   - group-4 dry-ring starts ≥ 50 and S7 ≥ 3 at t = 0 and step 72;
   - the F1 rule: `_w_record_kernel` counts equal up to one trailing lookahead record (as RT8), the `builds`
     diagnostic excluded, every other kernel count exact, all values bitwise.
2. **RW6 / rw_reflection:** every in-range z is returned bitwise unchanged (the fold is the identity in range);
   out-of-range z keeps the old formula.
3. **G6.4b** rw_well_mixed_production, linear only: the report-only sweep over the test settings S1-S6 of
   tolerances.yaml. It never asserts against a threshold. It is run by a driver outside the pytest collection, at
   the place v1.98 names. Write the driver and say how the conductor runs it. It runs after B4, not now.
4. **Q5 readings:**
   - SN1: the 12 first-of-month 2013 dates at the box corners and centre;
   - SN2 / IF5 (5): glamt / gphit from the derived mesh file;
   - RW4: K'' read literally, float64; KZ3's counts disjoint (land → negative → outside-valid);
   - KZ2: F-KZ facts (votkeavt, _FillValue 1.0e20);
   - TS4: readings (i) the NaN-count rows and (ii) a dry / rule-4 larva at z = 0 stays ALIVE;
   - IF4: float32;
   - VG7: G-2, the permuted rerun via a permuted checkpoint copy + resume; G-3, capture via
     device_step(..., bio_hook=BiologyLaunch(..., capture=allocate_bio_capture(...))).
5. **Fixture root:** switch _biolib.P6_FIXTURE_ROOT (and the _bglib constant) from ~/data/staging/p6 to
   ~/data/golden/p6, with the same subfolder names (sun, kz, temperature_r2, biology_off_r2).
   - Do this ONLY if ~/data/golden/p6/<folder>/PROVENANCE.json exists for all four (the oracle-keeper is copying them
     in parallel, P6-O4c). Otherwise leave staging and say so in the report.
6. **The spline is postponed (D-282).** No spline test. BC1_KEYS stays at 31 keys.

Then run both suites on the stubs:
- `orchestra/bin/run python tests/check.py stub-failures bio`, and the same for biogpu (use the existing command
  form).
- The class "other" must be 0. Report the counts (stub / assert / code / skipped / other / passed).
- Do NOT freeze. The freeze follows the human's CP2 approval.

## Files to read
- MERGE_SPEC.md v1.98 Phase 6 part (VG5a, BS14, RW3, RW4, RW6, KZ2, KZ3, SN1, SN2, TS4, IF4, IF5, VG4, VG7, the test
  map).
- gates.yaml / tolerances.yaml group P6.
- orchestra/reports/P6-T1g-architect.md, P6-T1i-architect.md, P6-T1j-architect.md, P6-O4-oracle-keeper.md
  (P6-O4b / O4c).
- Your earlier reports P6-T2a..T2e.

## Files you may write
tests/contract/bio/, tests/contract/biogpu/ (your draft files, and new driver files where v1.98 places them).

## Tests / budget / dependencies / out of scope
- Suites bio and biogpu on the stubs: class "other" 0, passed 0 except tests that need no implementation.
- Budget: 2 attempts.
- Dependencies: main v1.98.
- Out of scope: contracts, golden, src/, tolerances, freezing.

## Report path
Final message; the conductor saves it as orchestra/reports/P6-T2f-test-engineer.md. It contains:
- the files changed, with the reason per change (row id);
- the stub-failure counts per suite;
- the G6.4b driver command;
- questions;
- any guard log.
