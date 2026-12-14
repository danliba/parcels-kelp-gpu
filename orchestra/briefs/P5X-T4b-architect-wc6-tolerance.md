# P5X-T4b — architect: amend WC6 tolerance to abs 5.0e-9 m/s (D-257)

## Goal
Amend the approved v1.81 as follows:
- WC6 and the OPEN-120 record: abs_e 1.0e-9 → 5.0e-9 m/s, rel 0.
- tolerances.yaml P5c `wc_equals_w_fixed`, for G1.4c and G1.4d: the same change.

Record the basis: the P5X-T5 dry run, box-wide per-day max 1.19763e-9 m/s on record 9 at (41, 358, 235). That is
0.24 of the new abs, inside the abs / 3 rule. The separation from X-R4E (≥ 1.64e-7) and from uncorrected W (≥ 5.4e-7)
stays.

Update every place where 1.0e-9 is that tolerance, or a ratio derived from it, in v1.81 and in the P5c YAML. That
includes:
- `exclusion_still_needed` and `residual_detected`, if they use abs_e: state their thresholds;
- the dry-run precondition text, which keeps the abs / 3 rule.

Surface and floor stay abs 0 (D-256), and nothing else changes. Use the house style: "changed 2026-12-14, P5X-T4b,
reason D-257; was ...". Units: m/s only.

## Files to read
- `orchestra/DECISIONS.md` D-254..D-257.
- `orchestra/reports/P5X-T5-test-engineer-attempt1.md`.
- MERGE_SPEC v1.81 (search "### v1.81").
- gates.yaml and tolerances.yaml, group P5c.

## Files you may write
`orchestra/contracts/MERGE_SPEC.md`, `orchestra/contracts/tolerances.yaml` (and `gates.yaml` only if a note there
quotes the number).

## Tests that must pass
None. The conductor checks that the YAML parses.

## Attempt budget
1.

## Dependencies
main at the current head.

## Out of scope
- Any other rule.
- The test files.

## Report
Return the ORCHESTRA section 8 report with the change list as your final message. The conductor saves it as
`orchestra/reports/P5X-T4b-architect.md`.
