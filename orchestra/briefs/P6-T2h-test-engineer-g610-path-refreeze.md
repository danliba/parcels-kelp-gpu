# P6-T2h — test-engineer — G6.10 INFO-line checkpoint path (D-291 P6) + refreeze to v1.99

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule).

## Goal
1. **G6.10 fix (D-291 P6; MERGE_SPEC v1.99 BS14 and P6.G6.10 text).**
   - Problem: `tests/contract/biogpu/_bglib.py` `info_problems` (l.723-735) compares the "KELP path:" INFO lines
     verbatim. F-OFF's line "KELP path: resumed from checkpoint <path> at step <n> device=<d>" holds the fixture
     build's staging path, so the identity test fails on every build (P6-B12a / B12a2 reports).
   - Fix: replace only the <path> token of "resumed from checkpoint <path>" by a placeholder on both sides before
     comparing. Everything else stays exact, including the step number and the device.
   - Use the rule's exact text from MERGE_SPEC v1.99 (BS14 / the P6.G6.10 tolerance row). If the text and this brief
     differ, the contract wins; report the difference as a question.
   - Add one small unit test of the normaliser: two lines differing only in the path → equal; differing step or
     device → not equal.
2. **Refreeze the tests manifest.** It must cover the changed test files and the v1.99 contract files (commit
   450e3948), with the usual freeze command used in P6-T2g.
   - Before freezing, confirm that MERGE_SPEC / gates.yaml / tolerances.yaml load through the existing loaders /
     check.py.
   - After freezing, `python3 -I orchestra/bin/verify_manifests.py check` must show no tests-manifest mismatch. The
     71 "golden: not in manifest p6/..." lines are expected until the human's golden freeze; list anything else.

## Files you may write
- tests/contract/biogpu/_bglib.py (info_problems only), a test file for the normaliser in tests/contract/biogpu/;
- tests/MANIFEST.sha256 (via the freeze command);
- commit on main as in P6-T2g.

## Tests
`orchestra/bin/run python tests/check.py ...` with `--task P6-T2h`:
- the new normaliser test passes;
- test_g610_biology_off is collected without errors. It may still fail on the stubs: main has no biology code, but
  the biology-off run itself must pass. If it fails for a reason other than the path, report it.

## Attempt budget / dependencies / out of scope
- Budget: 3 attempts.
- Dependencies: v1.99 (450e3948).
- Out of scope: src/, contract files, golden data, any tolerance.

## Rules / report
- One command per Bash call; Python only via orchestra/bin/run (verify_manifests via `python3 -I`, as ORCHESTRA
  says).
- A guard refusal means stop and report it to the conductor; never work around it (no other tool, script, heredoc,
  wrapper or agent). D-267 / D-273 M5 exceptions apply as in _phase6.md.
- Final message = report for orchestra/reports/P6-T2h-test-engineer.md: the commit, results ids, check output.
