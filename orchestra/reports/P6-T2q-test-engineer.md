# P6-T2q test-engineer report: GPU run-path tests for the sun table and for Kz
Brief: briefs/P6-T2q-test-engineer-gpu-run-path.md · Saved by the conductor (condensed). Test-only branch
worktree-agent-aaf7ea6920d8245d6, tip 543138b8 (on main 1eff12b1). Trial branch p6-t2q-trial 86fe26f2 = that + 0bef2c44.
NOT MERGED, NOT FROZEN: T1 is open.

## Tests (biogpu: test_g65_run_path_sun.py, test_g65_run_path_kz.py, helpers added to _bglib.py; read by the conductor)
A. Sun, 300 larvae, 108 steps from 2013-10-01 12:00 UTC, over two date changes, with Wc: the device table = the host table at every
   step (SN2); GPU kernel = CPU twin at every step, bitwise (SN3, DV1-DV4, MB5); resumed = unbroken per id (BS12); ledger = plan
   (BS10). The kernel test fails if no larva swims at a sunrise or sunset; seen: 120 up on 10-01, 300 down and 299 up on 10-02.
B. Kz, constant and file mode over a record change, 90 steps: the same four checks, plus the ring bytes of KZ7.

## Results (checked by the conductor)
| Run | Result | Results id |
|---|---|---|
| Without task 3 | 0/13, all not built, as intended | biogpu/0000000132 |
| With task 3 (86fe26f2) | A 4/4; B 0/9, all task 4 not built | biogpu/0000000134 |
Two earlier trial runs (0128, 0130) each failed one A test through faults in the test itself, corrected without weakening an
assertion. The final files ran once on the trial branch. B has never run past "not built": expect test faults when task 4 lands.

## Decisions for the human
- T1. VG7 says "no production or test run through the run path captures". Four of the test functions (two sun, two Kz: the kernel
  comparisons and the device-table checks) read the step's state during such a run, through a wrapper around `device_step`. No source is changed, and
  production runs still never capture. The conductor's brief asked for this without noticing the sentence. Rec.: allow it for
  these tests, and reword the sentence at the next contract edit. The resume and ledger tests do not use it.
- T2. G6.5 in gates.yaml names its test files one by one; the two new files are in no gate. Rec.: add them at the same edit, before
  gate P6.

## Not covered
Clock mode and depths by age class through the run path; other dates; the ledger per tag.

Guard check: no refusals. Slips: _bglib.py was extended with a shell heredoc although the prompt asked for Edit / Write; a co-author
trailer was removed by amending an unshared commit; one run had a time limit on its own process, which did not fire.
Cost: 221,933 tokens, 73 tool uses, 2,428.3 s.
