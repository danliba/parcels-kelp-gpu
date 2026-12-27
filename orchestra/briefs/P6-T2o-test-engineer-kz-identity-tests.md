# P6-T2o — test-engineer — the Kz file's identity at resume (D-298 Q3; MERGE_SPEC v2.01)

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule). Then read MERGE_SPEC v2.01 (its section; v1.77 AC12
(v) "Kz file" and its test idea; BS12; KZ2, KZ3) and the existing test_ac12v_* tests in
tests/contract/bio/test_g61_temperature_config.py, whose pattern this follows.

## Goal
Add tests to tests/contract/bio/test_g64_kz_file.py for AC12 (v)'s test idea "(v) Kz file", all its cases:
- the last entry of the meta's `forcing` has the Kz file's realpath, size and sha256 and comes after `temperature_file`'s;
- one stored Kz value changed (equal shape and time axis): the resume raises ValueError naming that file and "sha256";
- an unchanged copy under another path resumes;
- `kz_source = "constant"`: no entry for a Kz file, the other entries equal.
`kz_file` is a symbolic link in tmp_path that you re-point (resume reads the saved path). The F-KZ files hold two records;
make a scratch Kz file with the fieldset's own time axis (KZ2). Never write under ~/data. Do not change or loosen any existing
test in the file. Shared helpers already in _biolib.py may be used, not changed.

## Where to work
Your own harness worktree (from main): ONE test-only commit on top of main. Do NOT freeze.

## Files you may write
tests/contract/bio/test_g64_kz_file.py only.

## Tests (`orchestra/bin/run python tests/check.py suite bio -k test_g64_kz_file`, ORCHESTRA_LOCK_TIMEOUT=21600)
- Kz file mode is not built yet (BUILD task 4): the new file-mode tests must FAIL with the task B4 NotImplementedError. The
  constant-mode case may pass; say so. Nothing else in the file changes its outcome.
- Check the scratch file's construction separately (dims, time axis equal to the fieldset's) so that a later failure is not a
  test error.

## Attempt budget / dependencies / contract / out of scope
- Budget: 5 attempts per failure signature. Dependencies: contract v2.01, tasks 1+2 merged.
- Out of scope: src/, contracts, tolerances, golden data, any other test, freeze-ids.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. Use the Edit tool; no heredoc scripts, no `sed -i`. Never kill
  a process. No co-author trailers, no push, no reset.
- A guard refusal means stop and report it; never retry it with another command.
- Final message (section 8) for orchestra/reports/P6-T2o-test-engineer.md: commit sha, the new test names, results ids,
  how the scratch file is made, questions.
