# P6-T2s test-engineer: R1 and R2 corrections, and the capturing run-path tests (T1), D-309
Read orchestra/briefs/_phase6.md first.

**Goal.** Apply three answers of the human (D-309) to the tests, then run the four tests that waited for T1.
**Read.** D-309; reports/P6-B4n (R1, R2), P6-T2q, P6-T2r; MERGE_SPEC RW3, RW4, KZ4, VG7; tests/contract/bio/_biolib.py
`substeps_reference`; tests/contract/bio/test_g64_random_walk.py; tests/contract/biogpu/test_g65_run_path_kz.py.
**Write.** Those three test files only. A logged change of frozen tests, reason D-309.

**Changes**
- R1: in `substeps_reference`, a scalar Kc is Kc at EVERY W point of a wet column, the floor point k = nlev included (RW3). The file mode
  (K_nlev = 0) stays. Correct the texts of the helper and of test_rw4_substeps_synthetic_profiles_and_constant_mode if they say otherwise.
- R2: in test_rw4_substeps_equal_the_literal_float64_scalar_reading, remove the assertion that the mesh has a one-level column and check
  the one-level case on a small synthetic mesh object with the fields `kz_substeps` reads, against the same `_scalar_n` reference, for
  both settings. All existing comparisons stay. No tolerance changes.
- test_g65_run_path_kz.py: the module docstring no longer says that task 4 is not built.

**Start.** In your worktree: branch p6-t2s-tests at 543138b8. Commit the changes there alone. Branch p6-t2s-trial from it, with
`git merge --no-edit ae6474fd` (task 4 code, not merged into main).

**Must pass, on p6-t2s-trial** (`ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite ... --task P6-T2s`)
- bio -k g64: all pass. The changed one-level check must be able to fail: show it once in scratch, not in the tree.
- biogpu --gpu -k "run_path": all 13 pass, the four capturing tests included (T1 is approved). They have run for the sun only; for mixing
  a test fault is possible: correct it from the contract clause. A code fault: report with evidence, do not fix it, do not weaken a test.
- In the report: did mixing move larvae on the GPU run path, how many, by how much.

**Budget.** 3 attempts. **Out of scope.** The refreeze, gates.yaml (T2), contracts, src/, S1, the new temperature rule (D-308).
**Working rules.** One command per Bash call; long suites in the background, no polling; Edit / Write, no heredocs, no `sed -i`; no
co-author trailer, no push; after a guard refusal do not retry with another command, log it.
**Report** (final message; saved as reports/P6-T2s-test-engineer.md): commits, what changed with its reason, results ids, guard refusals.
