# P6-T2u test-engineer: the approved limit in the linear-field test (D-313)
Read orchestra/briefs/_phase6.md and D-312, D-313 first.

**Goal.** test_ts2_linear_field asserts the human's limit: P6.G6.1 temperature_linear, abs 1.0e-12 degC (tolerances.yaml), decided before any result.
**Start.** In your worktree: branch p6-t2u-tests at the tip of p6-t2t-tests (358519d5).
**Write.** tests/contract/bio/test_g61_temperature.py only.
**What.** After the recorded property: compare the largest difference (exact fraction, from the float64 value that `sample_temperature` returns) with the
limit read from tolerances.yaml through the existing helper, never typed in. Correct the docstrings that say "not judged". The field and the limit
stay as they are. One commit.
**Check.** The file collects. The code is not on this branch, so the test still fails for that reason; it is run on the trial branch of the build.
**Out of scope.** Everything else. No heredocs, no `sed -i`, no co-author trailer, no push. After a guard refusal: log it, do not retry.
**Report** (final message, short): commit, the changed lines.
