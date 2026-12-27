# P6-B3m — integration-engineer — T-cell coordinates on the converted mesh (BUILD task 3, first step; IF5 (5))

Spawn only after tasks 1+2 are merged into main. Read orchestra/briefs/_phase6.md first (guard rules D-299 / D-300, mismatch
rule D-285). Then read MERGE_SPEC SN2 ("Where the T-cell coordinates come from"), IF5 (5), the `sun_table` stub in
src/parcels/gpu/bio/interfaces.py, `ConvertedMesh` in src/parcels/kelp/interfaces.py and src/parcels/kelp/_conversion.py.

## Goal
`sun_table(mesh, date_utc, zenith_deg, t_date_start)` needs glamt / gphit of the derived mesh file. IF5 (5) leaves the form to
the implementer: "an added parameter at the END, or a host object carrying them". Use the second form: the mesh object that
`convert_mesh` returns also carries `glamt` and `gphit`.
- float64 (ny, nx), the file's values unchanged, read once on the host inside `convert_mesh`; never interpolated or
  recomputed from the F points.
- The approved fields of `ConvertedMesh`, their order, values and equality stay as they are. The two arrays are NOT new
  contract fields: carry them in a way that no frozen test, no interface binding check and no existing consumer notices.
- A derived mesh file without glamt / gphit must still convert exactly as today; only the sun table may refuse it later
  (that refusal is P6-B3a's).
- Reason for this form: the frozen tests call `sun_table` with four arguments on `convert_mesh`'s object.
If this cannot be done cleanly without editing an interfaces.py or a test, stop and report the options.

## Files you may write
src/parcels/kelp/_conversion.py only.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-B3m`, ORCHESTRA_LOCK_TIMEOUT=21600)
- conversion, mesh: all pass, as on main. biogpu --gpu, `-k g610`: all pass.
- Scratch check (not a test result): `convert_mesh(<derived Peru mesh>)` gives glamt / gphit bitwise equal to the file.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: tasks 1+2 merged.
- Out of scope: `sun_table` itself (P6-B3a), the run path (P6-B3b), tests, contracts, interfaces.py.

## Rules / report
- Work only in your own worktree (from main). One command per Bash call. Python only via orchestra/bin/run. Use the Edit
  tool; no `sed -i`, no heredoc scripts. Never kill a process: the human may run an analysis on this laptop.
- Commit; no co-author trailers, no push, no reset. A guard refusal means stop and report it.
- Final message (section 8) for orchestra/reports/P6-B3m-integration-engineer.md: branch, commit, how the arrays are carried
  (attribute names), results ids, guard refusals, questions.
