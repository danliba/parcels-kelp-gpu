# P6-B3b integration-engineer report: the sun table in the run path (SN2)
Brief: briefs/P6-B3b-integration-engineer-sun-run-path.md · Saved by the conductor (condensed). Branch
worktree-agent-ae6c6e0486632bf71, commit 0bef2c44 (on 85f9f37b). NOT MERGED: task 3 waits for S1.

## Built (_run.py only, +53 / -8; diff reviewed by the conductor, nothing wrong found)
- The refusal of astronomical mode with swimming is gone. The host builds the table at setup and when the UTC date of t_end changes.
- CPU: the twin gets the table. GPU: uploaded on the step stream when its date differs from that of t_end.
- A resume rebuilds the table; nothing new in the checkpoint. Clock mode, v_max = 0 and biology off build none.
- New ValueError: astronomical mode with v_max > 0 on a time axis without dates. Independent of the S1 formula.

## Results (counts and failure files checked by the conductor)
| Run | Result | Results id |
|---|---|---|
| bio, full | 195/227 | bio/0000000119 |
| biogpu -k "g65 or g610" | 50/57 | biogpu/0000000122 |
| runloop | 187/187 | runloop/0000000123 |
- bio's 32: 1 is S1; 20 are task 4 placeholders; 11 are the recruitment tests (script merged since, 6250c199). biogpu's 7: task 4.
- CPU diagnostic, not a test result: 200 larvae, 144 steps over two date changes. Resumed = unbroken bit for bit; the table's date
  was right at every step; all larvae at 25 m at the mid-day steps checked, 191 to 194 of 200 at 5 m at night (four traced:
  still swimming up).

## NOT COVERED ON THE GPU
No test runs astronomical mode through the GPU run path: the upload at a date change, the run-path kernel's sun branch, resumed =
unbroken, ledger = plan. Followed up by P6-T2q. Task 3 is not merged before that test passes.

Guard check: no refusals. Cost: 185,971 tokens, 52 tool uses, 6,063.7 s (mostly waiting for locks).
