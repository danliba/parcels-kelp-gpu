# P6-B3a — numerics-engineer — sun times, sun table and astronomical migration (BUILD task 3, module part)

Spawn only after tasks 1+2 are merged into main. Read orchestra/briefs/_phase6.md first (guard rules D-299 / D-300, mismatch
rule D-285). Then read MERGE_SPEC rows SN1-SN5 and DV1-DV7 (v1.88 / v1.89), TS6, BS6, BS8, BS10, MB1-MB5, the B3 names in
src/parcels/gpu/bio/interfaces.py and src/parcels/gpu/cuda/bio/interfaces.py, and orchestra/reports/P6-B12a-*.md.

**Start from** your harness worktree (main with tasks 1+2 merged): `git merge --no-edit <P6-B3m commit>` (the conductor names
it in the prompt). It puts glamt / gphit on `convert_mesh`'s object (IF5 (5); see its report in the prompt).

## Goal
Replace the task B3 placeholders:
- gpu/bio/_bio.py: `solar_event_times` (SN1), `SunTable` / `sun_table` (SN2), and the astronomical day / night in the CPU
  twin (SN3: OR over the three solar days, half-open intervals, float64 compares, end element's T cell).
- cuda/bio/_biodev.py: `upload_sun_table` and the astronomical day / night in the biology kernel and its launch
  arguments. Tables use the arrays already allocated and planned (`bio_sunrise`, `bio_sunset`).
- `sun_table` keeps its four parameters and reads the T-cell coordinates from the mesh object (IF5 (5), the "host object"
  form). A mesh object without them: ValueError naming glamt / gphit.
- No trigonometry on the device or in the CPU twin (SN4, MB4): sun times are host values.
- Clock mode (SN5) and the migration rules DV1-DV6 exist already: they stay bit for bit as they are.
- The step kernel (`_kernels.py`) stays unchanged. Report the biology kernel's parameter bytes (limit 4,096 B on sm_61;
  3,528 B before this task). If it does not fit, stop and report. Budget: task 4 (Kz file mode) will need roughly 330 B more
  (two 3-D and two 2-D arrays), so aim for at most about 200 B here. If you need more, report it.

## Files you may write
src/parcels/gpu/bio/_bio.py, _bcore.py; src/parcels/gpu/cuda/bio/_biodev.py. If an interfaces.py change seems needed, stop
and report it.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-B3a`, ORCHESTRA_LOCK_TIMEOUT=21600)
- bio, `-k g63`: all pass (tolerance P6.G6.3 sun_times and migration_bounds, unchanged).
- biogpu --gpu, `-k "g65 or g610"`: test_g65_migration_bitwise all pass; nothing that passed on main fails. The B4
  placeholders stay the only allowed failures.
- gpu --gpu, `-k "g43 or g41"`: all pass.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: tasks 1+2 merged, P6-B3m, F-SUN (golden, read-only).
- Out of scope: the run path (P6-B3b), Kz file and sub-steps (B4), tests, contracts, tolerances.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No `sed -i`, no heredoc scripts. Never kill a process: the
  human runs a separate analysis on this laptop.
- Work only in your own worktree. Commit as you go; no co-author trailers, no push, no reset.
- Log every guard refusal: the command, the message, what you did next.
- Final message (section 8) for orchestra/reports/P6-B3a-numerics-engineer.md: branch, commit, files, results ids,
  parameter bytes, failures with reasons, guard refusals, questions.
