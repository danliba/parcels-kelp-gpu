# P6-T1n — architect — contract texts for M1 and M3, test-input note for M2 (D-296)

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule), then D-296 in orchestra/DECISIONS.md and
orchestra/reports/P6-B12b-integration-engineer.md.

## Goal: MERGE_SPEC v2.00 or the next number in your numbering (targeted amendment, not r3), these points only
1. **M1 (BS6 (4), BS5, IF3).** The biology kernel also writes `state` = 0 for a listed slot whose kelp_status is already
   DEAD when the biology kernel starts (BS5's pair (DEAD -> DEAD, NONE) -> Success 0). The slot_state condition is FK2's
   (PENDING or ACTIVE), as for the slots where B ran. The step kernel, its arguments and `_derive_state` stay unchanged.
   - Result: `state` is equal on CPU and GPU at every step after a death, in the SoA and in `soa__state`.
   - Capture, B, the death record and every biology column stay unchanged for such slots.
   - Add a test idea: a run in which larvae die, with `state` compared CPU vs GPU for later steps and in the checkpoint.
2. **M3 (AC12, BS12).** With [biology], the resolved temperature_file is a forcing file for AC12's identity: realpath
   recorded and not compared, size and sha256 compared, and a difference raises ValueError as AC12 states.
   - Fix its place in the list (recommended: last, after w_file) and what the message names.
   - Say what happens when it is the same file as the fieldset's T.
   - Without [biology] the list and the checkpoint stay exactly as today (BS14).
   - Add a test idea: resume with a changed temperature file of equal shape and time axis raises; an unchanged copy
     under another path resumes.
3. **M2, texts only if needed.** The human approved adding known edge starts to the input of
   test_neutral_biology_columns_are_as_predicted, so that larvae really leave the domain; the test must fail if none
   does. If a contract, tolerances.yaml or gates.yaml text fixes that test's release set, amend the text. State which
   existing fixture's known OUTSIDE starts to use (e.g. F-E), so the test-engineer need not choose.
   - Keep the bitwise identity test's meaning. No tolerance number changes.
4. Change log, decision-coverage rows (D-296), end marker. gates.yaml / tolerances.yaml: text only, no number, gate, kind,
   suite, flag or test path changed.
5. **Interfaces.** Amend only the docstrings that points 1 and 2 touch, in the worktree
   /home/danli/bench-runs/p6-if12/wt (branch p6-if12-stubs), NOT in the main checkout. The conductor commits there and
   re-archives the diff. No signature changes; if one seems needed, stop and report it.

## Files you may write
- Main checkout: orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml.
- /home/danli/bench-runs/p6-if12/wt/src/parcels/**/interfaces.py (docstrings only).

## Out of scope
H2, H3 and the P6-T1m questions Q1 / Q3 / Q4 (still with the human); any number; tests; src/ code.

## Tests / budget / dependencies / report path
- Tests: none to run (the conductor checks the diff and that both YAML files parse). Budget: 1 pass.
- Dependencies: v1.99.
- Do not commit. Final message = report for orchestra/reports/P6-T1n-architect.md: the list of changed rows with old -> new
  in short, the interface docstrings changed, the starts named for point 3, and questions for the human.
