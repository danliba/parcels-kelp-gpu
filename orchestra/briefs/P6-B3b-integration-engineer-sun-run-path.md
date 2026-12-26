# P6-B3b — integration-engineer — sun table in the run path (BUILD task 3, integration part)

Spawn after P6-B3a has reported. Read orchestra/briefs/_phase6.md first (guard rules D-299 / D-300, mismatch rule D-285).
Then read MERGE_SPEC rows SN2 (when the table is built and where the T-cell coordinates come from), SN3-SN5, BS7, BS10,
BS12, BS14, and orchestra/reports/P6-B3a-numerics-engineer.md.

**Start from** your harness worktree (main with tasks 1+2 merged): `git merge --no-edit <P6-B3a commit>` (the conductor names
it in the prompt).

## Goal
Make a run with `daynight_mode = "astronomical"` and vmax > 0 work end to end on CPU and GPU:
- remove the B3 refusal in kelp/run/_run.py;
- build the sun table on the host exactly when SN2 says (at setup, and once per simulated UTC date at the first step whose
  t_end falls on that date); give the same arrays to the CPU twin and, by one upload per date, to the device;
- a resumed run uses the same table as the unbroken run (nothing new in the checkpoint unless the contract says so);
- host work stays O(cells) per day, never O(particles);
- ledger == plan for such a run; biology off and clock mode stay bit for bit as on main.

## Files you may write
src/parcels/kelp/run/_run.py; src/parcels/gpu/device/_device.py only if strictly needed for the upload. If a numerics or
interfaces.py change seems needed, stop and report it.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-B3b`, ORCHESTRA_LOCK_TIMEOUT=21600)
- bio (full): failures only from B4 placeholders, tools/recruitment.py (Milestone 2) and tests of later tasks; list each
  with its reason. Nothing that passed on main fails.
- biogpu --gpu, `-k "g65 or g610"`: as P6-B3a, nothing worse.
- runloop: all pass.
- Diagnostic (scratch script, not a test result): a 2-day run over a UTC date change, checkpoint and resume in the middle:
  resumed == unbroken bitwise on each build; z of feeding larvae follows day / night.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: tasks 1+2 merged, P6-B3a.
- Out of scope: B4, B5, the prototype and any Exp B setting (the human's), tests, contracts.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No `sed -i`, no heredoc scripts. Never kill a process: the
  human runs a separate analysis on this laptop.
- Work only in your own worktree. Commit as you go; no co-author trailers, no push, no reset.
- Log every guard refusal: the command, the message, what you did next.
- Final message (section 8) for orchestra/reports/P6-B3b-integration-engineer.md: branch, commit, files, results ids,
  failures with reasons, guard refusals, questions.
