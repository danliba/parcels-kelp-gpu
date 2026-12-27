# P6-T2q test-engineer: GPU run-path tests for the sun table and for Kz (tasks 3 and 4)
Read orchestra/briefs/_phase6.md first.

**Goal.** Close a gap found by P6-B3b: the g65 tests call the twin API with their own tables, so no test drives (1) astronomical
day / night with v_max > 0 or (2) vertical mixing through the GPU RUN PATH (ParticleSet.execute, PARCELS_KELP_DEVICE = cuda).

**Read.** reports/P6-B3b, P6-B3a; briefs/P6-B4n, P6-B4i; MERGE_SPEC SN1-SN5, DV1-DV6, KZ2-KZ7, RW1-RW6, BS6, BS8, CK rules for
biology, IF5; the existing files in tests/contract/biogpu/ and bio/test_g63_sun.py, bio/test_g64_kz_file.py; src/ as needed.

**Write.** New file(s) in tests/contract/biogpu/, plus additions to _bglib.py if needed. No existing test changes. Nothing else.

**Tests, each naming its clause. Only assert what an existing contract clause states; add no tolerance, clause or gate id.**
A. Astronomical, v_max > 0, GPU run path, over at least one UTC date change and at least one sunrise and one sunset:
   1. the table on the device after a step equals the host `sun_table` of the UTC date of t_end bit for bit, before and after the
      date change (SN2). Compare with the code's own `sun_table`, never with F-SUN: the tests must not depend on S1's formula;
   2. the biology kernel's result equals the CPU twin on the captured state of the same step, bitwise, for steps on both sides of
      the date change and of one sunrise and one sunset; and the test must fail if no larva swims to another depth at them;
   3. resumed == unbroken bitwise per id, with the checkpoint before the date change and the end after it;
   4. device ledger == plan for this run.
B. The same four ideas for vertical mixing: constant Kz > 0, and Kz file mode over at least one Kz record change (ring, KZ7).
   B is not built yet: these tests must fail only for that reason (NotImplementedError), and you say so.
If a clause does not support one of these, leave that test out and report it; do not invent the rule.
Small runs: a few hundred larvae, existing fixtures, scratch inputs in pytest's tmp. No golden data written. Every run names Wc.

**Order.** Your worktree starts from main. Write the tests and commit them alone (test-only commit). Then create branch
p6-t2q-trial from it, `git merge --no-edit 0bef2c44` (task 3 code) there, and run the new tests on that branch.

**Must pass.** On p6-t2q-trial: part A passes: `check.py suite biogpu --gpu --task P6-T2q -k <your files>`. Part B collects and
fails as described. If a part A test fails, find out whether the test or the code is wrong; report a code fault, do not fix it and
do not weaken the test.

**Budget.** 3 attempts. **Out of scope.** The refreeze (separate step in the main checkout), test_sn1_... (S1), the G6.7 driver.

**Report.** Commit, tests with clauses, results ids, what stays uncovered, guard refusals. The conductor saves it.
