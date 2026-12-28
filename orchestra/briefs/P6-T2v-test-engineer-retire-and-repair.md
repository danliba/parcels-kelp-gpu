# P6-T2v test-engineer: retire the T-cell tests; repair the sun run-path test; one new coastal mixing test
Read orchestra/briefs/_phase6.md, D-308 to D-313, and the reports P6-T2t, P6-T2q, P6-B9n first.

**Part A (for the merge of the new temperature code). Branch p6-t2v-tests at 08ad2e97 (p6-t2u-tests).**
The human approved retiring the old T-cell tests (D-312). Replace the content of tests/contract/bio/test_g61_no_land_value.py and
tests/contract/bio/test_g62_no_land_value_run.py by a docstring that says: retired 2026-12-28, reason D-308 / D-312, what they tested, last commit
that holds them. No test function stays. Do not delete the files. Check that nothing imports from them. One commit. Do this part first, and
report its commit in the final message.

**Part B (tasks 3 and 4, NOT for main). Branch p6-t2v-sun at 846b97f0 (p6-b9n), Part A merged in.**
1. tests/contract/biogpu/test_g65_run_path_sun.py: settings with the v2.02 keys (no `length_init_mm`). Its larvae must feed for most of the 36 h run,
   so use a TEST INPUT egg duration (egg_duration_a small, others of D-308) and lengths just above the hatch length. Every assertion stays; if one
   cannot hold because of the new rules, stop and report it.
2. A new test: mixing with a Kz file acts on a larva in water whose temperature is NaN because land is in its stencil (TS4 (b)). On the CPU twin, and
   CPU = GPU bitwise. It must fail if such larvae are skipped (show this with a scratch copy, not by editing src/).
3. tests/contract/bio/scripts/g64b_sweep.py: the same key change, not run.

**Tests to run** (`orchestra/bin/run python tests/check.py suite <name> --task P6-T2v`, ORCHESTRA_LOCK_TIMEOUT=21600, background, no polling; the
conductor's long suites run first, expect to wait): on p6-t2v-sun: bio -k "g61 or g62 or g64", biogpu --gpu -k "sun or g64 or random_walk or run_path".
**Write.** tests/contract/bio/** and tests/contract/biogpu/** only. No src/, no tolerance, no freeze.
**Rules.** Edit or Write; no `sed -i`, no heredocs, no push, no co-author trailer. After a guard refusal: log it, never retry another way.
**Report** (final message): commits of both parts, changed lines with reasons, results with ids, slips.
