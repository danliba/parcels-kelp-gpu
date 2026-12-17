# P6-T1c — architect: Phase 6 stubs in src/parcels/kelp/run/interfaces.py (v1.95 IF5 (3)) + one alignment fix

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
Add to src/parcels/kelp/run/interfaces.py what MERGE_SPEC DRAFT r2 v1.95 (IF1-IF6, esp. IF5 (3)) assigns to it, as
stubs / docstrings following D-205 practice (a bound name whose implementation module exists must not break
`import parcels`; such amendments are written as "pending amendment, applied with the implementation" in the docstring
instead of changing the bound object). List from orchestra/reports/P6-T1b-architect.md "For P6-T1c": KelpStatus.DEAD = 5
(bound enum: if adding the member would change the implementation's behaviour or break import, record it as pending
instead); derive_parcels_state docstring pairs; KelpRunConfig `biology` field (pending if bound); resolve / load_run_config
docstrings for `[biology]` (refused with parity = true, WB1; refused on the stock path); read_tsw variable annotation (TS1);
the CPU run path notes (bio_apply after kelp_rk4_step, bio_record_exit before derive_parcels_state with T4's step_i;
check_fixed_dt; release_biology; C6 INFO " biology=on"); each as a branch a non-biology run never reaches (BS14).
Also: restore the alignment of the `mesh_path` row in resolve_run_config's defaults table (P6-M1 removed one space; make
it match the other rows). Do not change any other text. You cannot run code; say exactly what the conductor must check
(import parcels; the runloop suite).

## Files to read
orchestra/reports/P6-T1b-architect.md; MERGE_SPEC.md Phase 6 part (~l. 5178+; v1.95 IF1-IF6, BS4, BS5, BS14, BC1-BC3, TS1,
WB1); D-205 in orchestra/DECISIONS.md (search "## D-205"); src/parcels/kelp/run/interfaces.py; src/parcels/kelp/run/_run.py
(read only: how the interfaces are bound / imported).

## Files you may write
src/parcels/kelp/run/interfaces.py only.

## Tests / budget / dependencies
Conductor runs `import parcels`, the stub import checks and the runloop suite after you · 1 · main 9cc4986d.

## Out of scope
Any other file; contract edits (if v1.95 is unclear or impossible as written, report it as a question).

## Report path
Final message; conductor saves orchestra/reports/P6-T1c-architect.md (each addition, pending vs bound, and checks to run).
