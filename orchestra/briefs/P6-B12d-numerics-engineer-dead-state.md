# P6-B12d — numerics-engineer — state 0 for already-dead larvae in the biology kernel (D-296 M1)

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule). Then read MERGE_SPEC v2.00 (its section, BS6 (4)
"Already-dead larvae" and "State after a death", BS5, FK2) and Q1 in orchestra/reports/P6-B12b-integration-engineer.md.

**Start from** your harness worktree (main, contract v2.00): `git merge --no-edit 3dcfe63c`, then apply the interface diff
UNCOMMITTED with `git apply /home/danli/parcels-gpu/orchestra/archive/P6-IF12-stub-b12.diff`. Never commit interfaces.py.

## Goal
In `_kelp_bio_kernel` (cuda/bio/_biodev.py), write `state` = 0 for a listed PENDING / ACTIVE slot whose kelp_status is
already DEAD when the kernel starts, exactly as BS6 (4) states: nothing else of that slot is written, no capture entry, no
B. The step kernel (`_kernels.py`, `_derive_state`) stays unchanged (the human: "the movement kernel stays unchanged").

## Files you may write
src/parcels/gpu/cuda/bio/_biodev.py only.

## Tests (`orchestra/bin/run python tests/check.py suite ... --gpu --task P6-B12d`, ORCHESTRA_LOCK_TIMEOUT=21600)
- biogpu, `-k "g65 or g610"`: no failure beyond those listed in the P6-B12b report. The test-engineer corrects those and
  adds the state-after-death test in parallel (P6-T2k).
- gpu, `-k "g43 or g41"`: all pass.
- Diagnostic (scratch script under the GPU lock, not a test result): a short all-die run on CPU and GPU, `state` equal and
  0 for DEAD slots in later steps. Report the kernel's parameter bytes if they changed.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: 3dcfe63c, v2.00.
- Out of scope: tests, contracts, every other file, transfer performance (B12b Q7).

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No `sed -i`, no heredoc scripts. Never kill a process:
  the human runs a separate analysis on this laptop.
- A guard refusal means stop and report it to the conductor; never work around it. D-267 / D-273 M5 exceptions as in
  _phase6.md.
- Work only in your own worktree. No co-author trailers, no push, no reset.
- If g45 LT1 (0.5 s limit) fails: do not change it; report the launch, its time and the step.
- Final message (section 8) for orchestra/reports/P6-B12d-numerics-engineer.md: branch, commit, results ids, failures with
  reasons, questions.
