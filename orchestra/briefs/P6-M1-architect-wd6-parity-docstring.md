# P6-M1 — architect: WD6 docstrings mention `parity` (D-266 m1)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
P5X-AUDIT m1: MERGE_SPEC WD6 (row at ~l. 5002) requires the docstrings of `resolve_run_config` and
`load_run_config` in src/parcels/kelp/run/interfaces.py (l. ~147-209) to name the key `parity`, its default (false),
E-W1's refusal (continuity + residual without parity = true is refused) and the WARNING. Today they list mesh_path,
w_source, w_surface, w_file, on_exhausted, lifetime_s only. Add the missing text to both docstrings.

## Files to read
orchestra/contracts/MERGE_SPEC.md WD1-WD7 (~4997-5003) and the E-W1 / C1-C3 rows they cite;
src/parcels/kelp/run/interfaces.py 120-210; src/parcels/kelp/run/_run.py 117-256 (read only: actual behaviour);
orchestra/reports/P5X-AUDIT.md (m1).

## Files you may write
src/parcels/kelp/run/interfaces.py: docstrings of resolve_run_config and load_run_config only. No signature, type,
default or other text change; `KelpRunConfig` unchanged (WD6).

## Contract sections
WD6 (with WD2 / E-W1 for the wording).

## Tests that must pass
None run by you (no Bash). The conductor runs the runloop suite after the change.

## Attempt budget
1.

## Dependencies
main (gate-P5X f323902c and later).

## Out of scope
Any contract file; any other docstring or code. Parallel task P6-T1 (same agent type) edits orchestra/contracts/;
do not touch it.

## Report path
Final message; conductor saves orchestra/reports/P6-M1-architect.md (old and new docstring lines; WD6 text quoted).
