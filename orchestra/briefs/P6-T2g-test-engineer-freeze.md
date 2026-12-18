# P6-T2g — test-engineer: switch the fixture root to golden, final stub check, FREEZE the tests manifest (CP2, D-286)

Read orchestra/briefs/_phase6.md first (guard; exceptions; D-285 mismatch rule; orchestra/bin/run only; never plain
python3, never `sed -i`, no heredoc scripts).

## Goal
The human approved checkpoint 2 (D-286). The contract is final for the freeze: MERGE_SPEC v1.98 with P6-T1k, main
af2b9ac8. Golden is complete in ~/data/golden/p6/{sun,kz,temperature_r2,biology_off_r2}; the human runs the golden
freeze and chattr.
1. Switch `_biolib.P6_FIXTURE_ROOT` to `Path.home() / "data" / "golden" / "p6"` (one line; _bglib follows it). Update
   any comment that says "staging now". Change nothing else.
2. **YAML check:** load orchestra/contracts/gates.yaml and tolerances.yaml through your existing test helper or
   check.py's loader, under orchestra/bin/run. P6-T1k made a reason a folded scalar and P6-T1i added a `sweep`
   mapping. Report "both parse; P6 present". If the guard refuses the command because it names a contract path, use
   the read path your helpers already use. Do not work around it otherwise.
3. Run `orchestra/bin/run python tests/check.py stub-failures bio`, and the same with `biogpu`.
   - Expected class counts: bio "other" 0, passed 0; biogpu "other" 0 with the 1 fixture-only pass and the 4 G6.7 skips.
   - If anything changed from P6-T2f's counts, stop and report it. Do not freeze then.
4. Freeze: `orchestra/bin/run python orchestra/bin/verify_manifests.py freeze tests` (or the exact form the script
   requires). Then run `verify_manifests.py check` and report its output. The golden scope will still show the
   new p6 files as missing from the manifest until the human's golden freeze; that is expected. Any other mismatch:
   report it.
Do not commit; the conductor commits.

## Files you may write
tests/contract/bio/_biolib.py (the root line and its comment), tests/MANIFEST.sha256 (by the freeze command).

## Tests / budget / dependencies / out of scope
- Tests: the stub-failures runs above.
- Budget: 1 attempt.
- Dependencies: main af2b9ac8.
- Out of scope: any other test change, contracts, golden, src/.

## Report path
Final message; the conductor saves it as orchestra/reports/P6-T2g-test-engineer.md. It contains:
- the diff summary;
- the YAML result;
- the stub-failure counts;
- the freeze output and the check output.
