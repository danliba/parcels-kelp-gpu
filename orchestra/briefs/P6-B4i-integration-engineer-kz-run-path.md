# P6-B4i — integration-engineer — random walk in the run path (BUILD task 4, integration part)

Spawn after P6-B4n has reported. Read orchestra/briefs/_phase6.md first (guard rules D-299 / D-300, mismatch rule D-285).
Then read MERGE_SPEC rows KZ1-KZ8, RW3, RW4, TS1, BS7, BS10, BS12, BS14, BC1-BC3, v1.77 AC12 (v), IF5 (1), RT4, RT5, AS1,
D-298 Q3 in orchestra/DECISIONS.md, and orchestra/reports/P6-B4n-numerics-engineer.md.

**Start from** your harness worktree (main with tasks 1+2 and 3 merged): `git merge --no-edit <P6-B4n commit>` (the conductor
names it in the prompt).

## Goal
Make runs with mixing work end to end on CPU and GPU:
- **Constant Kz** (`kz_constant_m2_per_s` > 0): the static sub-step array of RW4, uploaded once.
- **Kz file mode** (`kz_source = "file"`): remove the B4 refusal in kelp/run/_run.py; KZ2's checks at the configuration check
  (time axis, dims, packed variable; ValueError naming `kz_file`); `KzRecord` in the CPU record cache (KZ8); a ring of
  `DeviceKzSlot`s parallel to the record ring, same depth and record index, filled by the prefetcher's reader thread with no
  CUDA call in that thread (KZ7, RT4). Cleaning counts logged once per record (INFO), capped columns once per record
  (WARNING) (KZ3, RW4).
- **Plan == ledger** with "kz" in the tracers (KZ7, IF5 (1)).
- **Resume:** `kz_file`'s size and sha256 go into the checkpoint's `forcing` identity like the temperature file (approved by
  the human, D-298 Q3): last, after `temperature_file`, only in file mode, one entry per realpath. A resumed run equals the
  unbroken run bit for bit.
- Biology off, and biology with Kc = 0, stay bit for bit as on main (BS14, G6.10).

## Files you may write
src/parcels/kelp/run/_run.py, src/parcels/kelp/io/_io.py, src/parcels/gpu/stream/_stream.py,
src/parcels/gpu/device/_device.py. If a numerics or interfaces.py change seems needed, stop and report it.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-B4i`, ORCHESTRA_LOCK_TIMEOUT=21600)
- bio (full): failures only from tools/recruitment.py and tests of later tasks; list each with its reason. Nothing that
  passed on main fails.
- biogpu --gpu (full): only the 4 prototype skips (F-PROTO).
- stream, runloop: all pass. gpu --gpu (full): all pass.
- If the 0.5 s limit (g45 LT1) fails: stop and report; never change the limit.
- Diagnostics (scratch, not test results; CPU, or inside a check.py run): a short run with a synthetic F-KZ file, checkpoint
  and resume in the middle: resumed == unbroken bitwise; CPU == GPU bitwise only if you can do it without GPU code outside
  check.py (otherwise report it as not covered).

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: tasks 1+2, 3 merged; P6-B4n.
- Out of scope: Wc (B5), the prototype and any Exp B setting, the real NEMO Kz file (KZ9), tests, contracts.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. Use the Edit tool; no `sed -i`, no heredoc scripts. Never
  kill a process: the human may run an analysis on this laptop.
- Work only in your own worktree. Commit as you go; no co-author trailers, no push, no reset. THIS TASK IS NOT MERGED
  without the human (D-303).
- Log every guard refusal: the command, the message, what you did next.
- Final message (section 8) for orchestra/reports/P6-B4i-integration-engineer.md: branch, commit, files, results ids, plan and
  ledger bytes in file mode, failures with reasons, guard refusals, questions.
