# P6-T1r architect: the interface stubs of v2.02 (IF5 (6))
Read orchestra/briefs/_phase6.md and D-311 first.

**Goal.** Apply IF5 (6) of MERGE_SPEC v2.02 to the stubs, so that the build can start. Nothing else.
**Read.** The contract as committed on p6-v202 (8266c00f): /home/danli/parcels-gpu/.claude/worktrees/agent-a5c73c197c6e218ff/orchestra/contracts/
MERGE_SPEC.md (Read / Grep, read-only), rows IF5 (6), TS2, TS4, BS9, BS10, BS11, BC1, GR7-GR9, MB4; the stubs; how _bio.py, _biodev.py and
_device.py define the same names (binding checks compare field lists).
**Write.** src/**/interfaces.py in your own worktree only.
**What.** Keys, settings and constants fields, `DeviceBioTables.t_axes`, `upload_bio_tables(..., t_axes)`, the static bytes line, docstrings. State in
your report the exact names, types and order, so that tests and code written in parallel agree.
**Out of scope.** The contract, code, tests; T1, T2, R3 texts.
**Report** (final message; reports/P6-T1r-architect.md): files, names in order, anything the implementation must rename. You have no
shell: leave the files uncommitted, the conductor commits them.
