# P6-B12c — integration-engineer — stock-path refusal of a config with [biology] (BC2, D-273 M6 Q1)

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule). Then read MERGE_SPEC v1.84 row BC2 and v1.83 BS14
(7), orchestra/reports/P6-B12b-integration-engineer.md, and the two test_bc2_* stock tests in
tests/contract/bio/test_g66_config.py.

**Start from** your harness worktree (main): `git merge --no-edit 3dcfe63c`, then apply the interface diff UNCOMMITTED with
`git apply /home/danli/parcels-gpu/orchestra/archive/P6-IF12-stub-b12.diff`. Never reset, never commit interfaces.py.

## Goal
Implement BC2's stock-path check exactly as the row states: at the start of every ParticleSet.execute that takes the
stock path, before any kernel runs and any output exists. Every silent case in the row stays silent, a FIFO is never
opened, and no biology or CUDA module is imported.

## Files you may write
- src/parcels/_core/particleset.py: only the call in the non-KELP branch of `execute`;
- a small helper in src/parcels/kelp/run/_run.py (or inline in particleset.py, if importing _run.py on the stock path
  would break BC2's "no import" rule or BS14).
interfaces.py only through the `git apply` above.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-B12c`, ORCHESTRA_LOCK_TIMEOUT=21600)
- bio, `-k test_g66_config`: all pass.
- runloop (the suite this change touches): all pass, as on main.
- biogpu --gpu, `-k test_g610`: all pass (biology off unchanged).

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature.
- Dependencies: 3dcfe63c, v1.99, the IF12 archive diff.
- Out of scope: tests, contracts, the dead-larva `state` question, checkpoint identity, anything else in B12b's report.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No `sed -i`, no heredoc scripts. Never kill a process.
- A guard refusal means stop and report it to the conductor; never work around it. D-267 / D-273 M5 exceptions as in
  _phase6.md.
- Work only in your own worktree. No co-author trailers, no push.
- Final message (section 8) for orchestra/reports/P6-B12c-integration-engineer.md: branch, commit, files, results ids,
  failures with reasons, questions.
