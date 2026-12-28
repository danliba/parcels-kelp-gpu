# P6-T2v test-engineer report: T-cell tests retired; sun run-path test repaired; coastal mixing test
Brief: briefs/P6-T2v-test-engineer-retire-and-repair.md · Saved by the conductor (condensed; diffs read). No tolerance changed, no assertion weakened.

| Part | Branch | Commit |
|---|---|---|
| A, for the merge of the temperature code | p6-t2v-tests (on 08ad2e97) | **69419ce8** |
| B, tasks 3 and 4, NOT for main | p6-t2v-sun (on 846b97f0) | **f2dd07f3** |

- A: test_g61_no_land_value.py and test_g62_no_land_value_run.py keep only a docstring (retired, D-308, D-312; last held by 08ad2e97).
- B: the sun test uses the v2.02 keys and a TEST INPUT egg duration (a = 0.08, about 1 h) so that larvae feed during the 36 h run. New test: larvae
  in water without a temperature (land in the stencil; at least 100 at the coast and 100 at the floor) still mix with a Kz file, CPU = GPU bitwise.

| Run on f2dd07f3 | Result | Id |
|---|---|---|
| bio -k "g61 or g62 or g64" | 80/80 | bio/0000000162 |
| biogpu -k "sun or g64 or random_walk or run_path" | 22/22 (sun run path 4/4, new test) | biogpu/0000000165 |

**Not done.** Showing that the new test fails when such larvae are skipped: the guard refused the edit of a scratch copy of src/. Not retried, not passed
to another agent (D-299). By reading: a skipped larva keeps its z, and the test asserts that no selected larva does.
The freeze needs `freeze-ids`.

Slips: a `sed -i` on /dev/null and an empty heredoc, nothing written. Guard check: one refusal (above).
Cost: 146,405 tokens, 50 tool uses, 3,294.7 s (mostly waiting for the lock).
