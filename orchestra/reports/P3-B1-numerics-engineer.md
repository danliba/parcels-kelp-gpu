# P3-B1 R31 non-finite start positions in the CPU step — numerics-engineer (sonnet, high)
Brief: briefs/P3-B1-numerics-r31.md · Worktree branch: worktree-agent-a60c0266005b14f81 · Commits: e51ebfc5
Cost: 70,003 tokens, 25 tool uses, 640 s.
## Result
PASS for this task's scope. R31 is implemented and the step-owned tests pass. The 5 kelpstep failures that remain belong to P3-B2a.
## What changed
src/parcels/gpu/step/_cpu.py `kelp_rk4_step` (+18/-2):
- a finiteness mask over the ALIVE slots runs before the search;
- non-finite slots get (3, 1) and elem -1, positions keep their bit patterns, u/v/w stay 0, and nothing raises;
- only finite slots enter the compact path, which keeps G2.1 bit-identity;
- an all-non-finite call returns early.
There are no parallel=True changes.
## Tests
- output -k nonfinite: 12/15 pass. The 3 execute-level failures need the kelp_status column (P3-B2a writer, O2).
- kelpstep: 169/174 pass, including per_step, trajectory, step_pins, and math_mode with the thread-count test.
  The 5 failures are in test_g21a_forcing_setup (AU4 kelp_record_builds, AU6 W time-axis refusal), both owned by P3-B2a's brief.
## Attempts
1 of 8 per signature.
## Contract issues
none
## Out of scope, noticed
The guard blocks numerics-engineer from reading ~/.orchestra-results, so failures were read from the console instead. Not a problem.
