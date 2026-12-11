# P5-B6 — integration-engineer — the built-in lifetime (BL1-BL11; D-199, D-202, D-205, D-209)
**Goal.** Implement MERGE_SPEC rows BL1-BL11 (end-of-file section "built-in lifetime", approved D-202; with D-209
OPEN-116 (b) and (P1)-(P4)): `KelpRunConfig.lifetime_s` (default None = off, BL8) in src/parcels/kelp/run/_run.py,
the age / retirement step (BL2), its place in the step (BL3), the Delete-path writes (BL4), the GPU host-side
retirement schedule and HD2 sync point (vii) with NO device code change (BL5), CPU path and Python-user-kernel case
(BL6), checkpoint / resume (BL7, CK7 incl. old checkpoints without lifetime_s loading as None and resuming
bit-identically), bench/soak.py per BL9 (the deletion record from the schedule), identity rule BL10, math mode BL11.
**Stub.** interfaces.py is not yours (D-205): apply orchestra/archive/P5-T1x-stub-lifetime_s.diff in your worktree
(`git apply`) so `import parcels` and the tests see the field, but DO NOT commit it (the branch check refuses
interfaces.py; the architect applies it in the merge commit). Your _run.py must match the stub exactly.
**Tests that must pass** (`--task P5-B6`, ORCHESTRA_LOCK_TIMEOUT=21600; each suite takes the machine lock itself; run
them only when your code is complete, one at a time): runloop (all, incl. the 58 G3.1b tests and the legacy-checkpoint
test), kelpstep (all except the G2.3c speed test), output, gpu --gpu (all except G4.2e, not yet in main), bench. Stream
G4.2d (10 tests) is run by the conductor on the combined merge (it needs the D-210 test edits and the D-212 fix).
**Parallel work.** Two other engineers are running (P5-B4b on _device.py; P5-B5 later on _context.py). Do not touch
_device.py or _context.py unless BL requires it; if it does, stop and report first.
**Files to read.** MERGE_SPEC BL1-BL11, PW9, CK7, CK8, CK11, CK13, HD2, SB1, SB2, DS2, DS3, K5, U6, SL1, SL4, C2;
DECISIONS D-199, D-202, D-205, D-207, D-209; tests/contract/runloop/test_g31b_builtin_lifetime.py, _bl.py,
scripts/bl_driver.py; tests/contract/stream/test_g42d_builtin_lifetime_gpu.py, _bllib.py; bench/soak.py;
orchestra/perf/P5-PW9-soak-host-profile.md.
**Files you may write.** src/ except interfaces.py; bench/; tools/. **Attempt budget.** 5 per signature.
**Out of scope.** tests, contracts, tolerances, device kernels. **Rules.** One command per Bash call; Write / Edit only;
Python via orchestra/bin/run; never kill; refused command: stop and report. Commit on your branch, no co-author trailers.
**Report.** orchestra/reports/P5-B6-integration-engineer.md (section 8).
