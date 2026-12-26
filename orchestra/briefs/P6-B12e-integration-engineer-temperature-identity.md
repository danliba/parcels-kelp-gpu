# P6-B12e — integration-engineer — temperature file in the checkpoint's forcing identity (D-296 M3)

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule). Then read MERGE_SPEC v2.00 (its section, AC12
incl. item (v) and its test idea, BS12, the notes in CK9 / CK11). After the diff below is applied, read the
write_checkpoint / resume_from_checkpoint docstrings in src/parcels/kelp/io/interfaces.py.

**Start from** your harness worktree (main, contract v2.00): `git merge --no-edit 3dcfe63c`, then apply the interface diff
UNCOMMITTED with `git apply /home/danli/parcels-gpu/orchestra/archive/P6-IF12-stub-b12.diff`. Never commit interfaces.py.

## Goal
With [biology], list the resolved temperature_file in the checkpoint's `forcing` meta and compare it at resume, exactly
as AC12 (v) states: position, one entry when it is the fieldset's T, size and sha256 compared, path recorded only, the
ValueError's wording. Without [biology], the list, meta, warnings and checks stay exactly as today (BS14).

## Files you may write
src/parcels/kelp/io/_io.py and src/parcels/kelp/run/_run.py. P6-B12c edits a small stock-path helper in _run.py in
parallel: keep your change local and do not reformat.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-B12e`, ORCHESTRA_LOCK_TIMEOUT=21600)
- bio, `-k "g61_temperature_config or g66"`: no failure beyond those listed in the P6-B12b report. The test-engineer adds
  the identity test in parallel (P6-T2k).
- runloop (it holds the checkpoint tests): all pass, as on main.
- biogpu --gpu, `-k g610`: all pass (biology off unchanged).
- Diagnostic (scratch script, not a test result): the cases of AC12 (v)'s test idea.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: 3dcfe63c, v2.00.
- Out of scope: tests, contracts, kz_file, any way to give a new temperature path at resume (with the human).

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No `sed -i`, no heredoc scripts. Never kill a process:
  the human runs a separate analysis on this laptop.
- A guard refusal means stop and report it to the conductor; never work around it. D-267 / D-273 M5 exceptions as in
  _phase6.md.
- Work only in your own worktree. No co-author trailers, no push, no reset.
- Final message (section 8) for orchestra/reports/P6-B12e-integration-engineer.md: branch, commit, results ids, failures
  with reasons, questions.
