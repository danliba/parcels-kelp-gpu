# P6 tasks 1+2: merge checks on the combined code (conductor, 2026-12-26)
Branch p6-b12-merge, commit 3b740c1e, worktree ~/bench-runs/p6-b12-merge. NOT MERGED into main.
Content: main 709b537f (contract v2.00, refrozen tests) + 8d51488c (B12c) + b0be857a (B12d) + 88bc3d5c (B12e), all on
3dcfe63c (B12b), + the interface diff (equal to p6-if12-stubs 1bb55382). No merge conflicts.

## Results
| Suite | Result | Results id |
|---|---|---|
| gpu, full | 274/274 | gpu/0000000102 |
| biogpu, full | 48 passed, 9 failed, 4 skipped | biogpu/0000000103 |
| bio, full | 187 passed, 36 failed | bio/0000000104 |

- 0.5 s limit (LT1): passed. Longest launch 0.132 s (`_soa_gather_kernel` step 41). No other heavy process was seen in
  WSL at the start of the run; work running directly in Windows is not visible from here.
- G6.10 (biology off changes nothing): passed.
- M1: passed on the GPU, 10,000 dead larvae on each build. This meets the acceptance condition in the P6-B12d report.
- M3: all four test_ac12v_* tests passed, including the refusal of a changed file and the resume with an unchanged copy.
- Out-of-domain test: passed, 27 larvae OUTSIDE.
- Manifests: "manifests OK". Each of the four engineering branches has 0 files outside engineering paths. The combined
  branch shows the 6 interfaces.py files of the conductor's own interface commit (D-205 practice), nothing else.

## Every failure and its reason
Reasons read from reruns of the failing files (bio/0000000105, biogpu/0000000106, bio/0000000107; no --task).
| Tests | Reason |
|---|---|
| biogpu x2, bio g63 x6 | sun times / sun table: NotImplementedError, task 3 |
| biogpu x7, bio g64 x17 | Kz file / sub-steps: NotImplementedError, task 4 |
| bio g66_recruitment x11 | tools/recruitment.py not built (Milestone 2) |
| bio g66_config x1 | N1, frozen-test error, line 479 (report P6-B12c). BLOCKS THIS MERGE |
| bio g63_migration x1 | N2, frozen-test error, below. A G6.3 (task 3) test: does not block this merge |
The 4 skipped tests need the prototype release set (task 6).

## N2: test_dv1_only_feeding_larvae_migrate (bio/test_g63_migration.py:110)
- The test starts larvae in stages 1, 2, 3, all with length 5.0 mm (the helper `_rig`), and a feeding length of 3.0 mm. In
  the step, GR4 (BS8 (6)) sets the stage from the length before migration (BS8 (7)), so all three are stage 3 and
  migrate. The code follows the contract; the test's start state contradicts it.
- Scratch diagnostic (not a test result): with lengths 1.0, 2.5, 5.0 mm, matching the stages, the result is exactly the
  expected 200, 200, 10 m.
- Not seen before because no earlier merge or task run selected g63 and reported the reason test by test.
- Proposed fix: lengths 1.0 / 2.5 / 5.0 mm for the three larvae in this test only; the expected values stay as they are.

## State
Tasks 1+2 meet every check except N1. After a yes on N1: test fix (brief P6-T2m, prepared), refreeze, rerun of
test_g66_config on the updated branch, then the merge into main.

## MERGED 2026-12-27 as 2fd1b9e6
After D-303: P6-T2m (N1, N2) merged, tests refrozen (27a925d5, P6-T2n: 11,278 tokens, 4 tool uses, 53.2 s), p6-b12-merge
updated to d44237c2 (src unchanged since 3b740c1e, so gpu/0000000102, 274/274, still applies).
- bio, full: 189/223, bio/0000000109. The 34 failures: task 3 x6, task 4 x17, recruitment x11 (reasons read test by test).
- biogpu, full: 48/61, biogpu/0000000110. 9 failures: task 3 x2, task 4 x7; 4 prototype skips. G6.10, M1, G6.5 kernel pass.
- N1 and N2 pass. Each engineering branch: 0 files outside engineering paths. Manifests OK. Main equals d44237c2.
