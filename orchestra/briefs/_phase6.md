# Phase 6 — shared rules for every brief (conductor, 2026-12-16, D-267)

- Decision input: orchestra/PHASE6-DECISIONS.md (binding) + D-267 in orchestra/DECISIONS.md (notes (a)-(f), the
  general host-compute rule, the section 3 correction: sun times from latitude, longitude and the date).
- GENERAL RULE (D-267): when a formula would break bitwise CPU = GPU, compute it on the host and pass the result to
  both paths, rather than simplifying the science.
- Contract holds equation forms only; every biology number is a run setting.
- GUARD RULE (D-266 m6, amended D-267): A guard refusal means stop and report it to the conductor; never work around it
  (no other tool, script, heredoc, wrapper or agent). ONE EXCEPTION: if the guard refuses a shell command only because
  its text names a protected path, and every file the command actually writes is one you may write, use the file-edit
  tools (Write / Edit) instead and log it in your task report (command, refusal message, files written). Any other
  guard refusal: stop and report.
- STANDING RULE (human, 2026-12-26, D-299): "After a guard refusal, never retry the same action with a different command.
  Use the file-edit tools under D-267, or stop and report. For a refused commit or git action, give me the command and
  I'll run it." Agents give that command to the conductor in their report; the conductor passes it to the human. A shell
  command rephrased so that the guard does not see the path is never allowed, even for a file you may write.
- READ EXCEPTION (D-273 M5; limited by D-299 until the human confirms its scope): if the guard refuses a READ-ONLY
  command only because its text names a protected path, redo the read with the Read tool only and log it in your
  report. Tests may read orchestra/contracts/tolerances.yaml through a test helper (established practice).
- Run every Python command through orchestra/bin/run (never python or pixi directly).
- Engineers return their task report (ORCHESTRA.md section 8) as their final message; they do not write it to disk.
- MISMATCH RULE (D-285): if the human's approved wording (numbers included) differs from what you find, do not
  "correct" it, not even as a slip. Report it to the conductor as a question for the human, with the evidence.
