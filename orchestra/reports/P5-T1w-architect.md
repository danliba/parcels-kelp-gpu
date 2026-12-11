# P5-T1w D-206 PW3 note; HD4 / BL5 `h2d:lifetime` bytes (proposal) — architect (opus, high)
Brief: briefs/P5-T1w-architect-d206-hd4-bytes.md · Worktree branch: none (main checkout) · Commits: conductor
Cost: 115,427 tokens, 53 tool uses, 329 s (from the agent's returned usage)
## Result
PASS. D-206 note written (approved); OPEN-116 and clarifications (P1)-(P4) written as proposed, pending human. YAML
parse OK (conductor). No approved rule, number, tolerance, gate, kind, suite or test changed.
## What changed
MERGE_SPEC: header l. 130-134; change log l. 1000-1020; v1.76 PW3 D-206 note l. 3848 (identity check before every
P5-B3 / tuning merge, merge condition not a gate; earlier "not decided" sentence marked superseded); v1.79 BUILD
placement pointer l. 4419-4423; open-item block l. 4429-4436; OPEN-116 l. 4437; (P1)-(P4) l. 4439-4469.
gates.yaml l. 264-271, tolerances.yaml l. 379-387: change-log comments only.
## OPEN-116 (pending human): what `h2d:lifetime` bytes count
HD4 (P5-T1v note): slot_state 1 B per retired slot + DS3 launch list; BL5 test idea, HD4 test cell, tolerance
P5b.G4.2d sync_points: bytes == retired count. Existing code counts the list under its own key `h2d:launch_list`.
(a) HD4 reading (one mixed key); (b) BL5 reading: slot_state only, list under h2d:launch_list (recommended; agrees
with 3 of 4 texts and the code's practice; frozen test passes unchanged); (c) leave both.
## (P1)-(P4) (pending human)
P1 C3 defaults list gains lifetime_s = none (docstrings with the D-205 stub commit); P2 PW9 "Rules" pointer to PW3's
D-203 / D-206 notes; P3 checkpoint format stays version 1 (CK9 precedent; resume refuses unknown keys); P4 GPU path
with Python user kernels: retirements ride h2d:user_kernel, no h2d:lifetime entry.
## Tests
None (no Bash).
## Attempts
1 of 1.
## Contract issues
OPEN-116 and P1-P4 pending human. OPEN-116 needed before the lifetime build's accounting; not PW10.
## Out of scope, noticed
v1.78 BUILD split note also names D-196 for BL (agrees, unchanged); BL9 "segment k + 29" naming and the G5.7 / P5.G5.6
"before F-B" sentences not handled (change-log pointers only). Tests manifest mismatches until the re-freeze.
