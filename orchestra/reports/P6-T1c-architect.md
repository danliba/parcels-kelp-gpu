# P6-T1c Phase 6 notes in src/parcels/kelp/run/interfaces.py — architect (opus, high)
Brief: briefs/P6-T1c-architect-run-interfaces.md · Main checkout · Commit: conductor, after the runloop suite

## Result
PASS — one file, docstrings only plus the one-space mesh_path alignment fix. Every v1.95
IF5 (3) item written as a dated "pending amendment" paragraph (DRAFT r2, pending the human's final OK); no enum member,
dataclass field, default, signature, annotation, _CONTRACT_NAMES entry, binding or stub body changed (D-205: adding
KelpStatus.DEAD or KelpRunConfig.biology now would raise ImportError at `import parcels`).

## Additions (all pending, applied with the implementation)
1 module change log (2026-12-17; v1.95 IF5 (3), D-270, D-205) · 2 KelpStatus DEAD = 5 (BS5; biology runs only; BEACHED
unused, BS14 / S11) · 3 KelpRunConfig last field `biology: BiologySettings | None = None` (BC2, BC3; None = off) ·
4 resolve_run_config: "biology" table via resolve_biology_table; absent -> as today; non-table -> ValueError (C2) ·
5 load_run_config: case 2 only; WB1 refusal of [biology] + parity = true (named error, no WARNING); stock path refuses a
run config with [biology] (BC2); C6 INFO " biology=on" only when set · 6 release_into_soa unchanged; release_biology in
the same write (BS11) · 7 derive_parcels_state: (ALIVE -> DEAD, NONE), (DEAD -> DEAD, NONE) -> Success 0 · 8 read_tsw
`variable` widened to str (TS1; pending, see Q3) · 9 record cache holds RecordTracer (+ KzRecord in file mode) · 10 CPU
run path: check_fixed_dt, release_biology, bio_apply (T4 step_i via BioStepScalars, PI9) then bio_record_exit then
derive_parcels_state; DEAD slot stays ACTIVE (K6); each a branch a non-biology run never reaches (BS14) · 11 mesh_path
row alignment restored.

## Conductor checks
- `import parcels`: OK. Binding active; KelpStatus = [ALIVE, BEACHED, OUTSIDE, NOT_RELEASED]; KelpRunConfig fields end
  in lifetime_s (no biology). Diff +116 / −9; the 9 removed lines are docstring closing lines extended (plus the old
  mesh_path row).
- An AST comparison with docstrings stripped was REFUSED by the guard (the command named this file as the cp source;
  only the scratchpad would have been written). Per the D-267 exception this fits, but it was not redone (logged in
  STATUS); the runloop suite is the check.
- runloop suite: 187/187 passed (4,730 s; results file runloop/0000000026-20261217T080653596494Z-8735403c26-dirty-main.json)
  -> committed 50f3e785.

## Questions for the human / architect (contract)
- Q1 stock-path refusal (BC2) vs BS14: the stock path never reads PARCELS_KELP_CONFIG today; refusing [biology] there
  would need it to read the file, so a stock run with a missing / invalid file would fail where it does not today
  (against "biology off changes nothing"). v1.84 does not say how the stock path learns of the table.
- Q2 where WB1 sits: statement says load_run_config; its test idea reads like resolve_run_config. Written per the
  statement (resolve_run_config does not refuse, like E-W1). Confirm.
- Q3 read_tsw annotation: kept pending (bound _run.read_tsw refuses other names today); one-line change if wanted now.
- Note: bio_record_exit has no step_i parameter; step_i goes into bio_apply via BioStepScalars. `biology` default None
  is forced by field order (reason in the docstring).

## Guard-rule exception uses
none (agent ran no shell).
Cost: 99,871 tokens, 43 tool uses, 261.7 s (agent usage).
