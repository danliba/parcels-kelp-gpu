# P6-M1 WD6 docstrings mention `parity` — architect (opus, high)
Brief: briefs/P6-M1-architect-wd6-parity-docstring.md · Main checkout (no worktree) · Commits: conductor commit after the runloop suite

## Result
PASS (pending the conductor's runloop suite) — the docstrings of resolve_run_config and load_run_config in
src/parcels/kelp/run/interfaces.py now name `parity`, its default (false), E-W1's refusal and the WARNING (WD6,
MERGE_SPEC l. 5002). No signature, type, default or code change; KelpRunConfig unchanged; no contract file touched.
## What changed (agent's account, checked against the diff by the conductor)
- resolve_run_config: keys paragraph for `parity` (bool, absent -> false, ValueError cases, checked not stored; RESIDUAL
  refusal lives in load_run_config); defaults-table row `parity false`; the "Parity runs never rely on these" sentence
  amended (old text kept in the mark).
- load_run_config: case 1 sentence (always CONTINUITY + FIXW, nothing to refuse, no WARNING); case 2 paragraph (E-W1
  refusal message quoted, the single WARNING quoted, FIXW logs none, WD1 restated, resume via CK7 not here).
- All marked "2026-12-16, P6-M1, reason D-266 m1". Diff: 1 file, +31 / -3 lines, docstrings only.
## Tests
Agent ran none (no Bash). Conductor: runloop suite (check.py suite runloop --task P6-M1); result recorded in STATUS.
## Attempts
1 of 1.
## Contract issues
none. Note: WD2 says the WARNING is on the `parcels` logger; _run.py l. 249 logs on its child `parcels.kelp.run`
(propagates to `parcels`). The docstring says both. No change needed.
## Out of scope, noticed
- Conductor correction: the agent reports the mesh_path defaults row (l. 175) as already misaligned. The diff shows
  this edit removed one space there (old row aligned). Cosmetic, inside a docstring; to be fixed in the architect's
  r2 interface-stub pass (conductor may not edit src/).
Cost: 42,800 tokens, 16 tool uses, 69.0 s (agent usage).
