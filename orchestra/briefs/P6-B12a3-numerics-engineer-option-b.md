# P6-B12a3 — numerics-engineer — biology as a second kernel (option B, MERGE_SPEC v1.99, D-291)

Read orchestra/briefs/_phase6.md and orchestra/reports/P6-B12a-numerics-engineer.md (incl. the B12a2 section) first.
Then read MERGE_SPEC v1.99 on main: the "v1.99 Decision round P1-P7" section; FK8, FK11, FK12, BH1, BH4, BS6, BS8 (4),
BS10, TS4, TS5, MB1-MB4, VG7, AS1 / AS4 notes, IF3, IF5 (1) (2).

**Start from** branch worktree-agent-ace5d6ca37d0604b4 @ ee2ce122 (P6-B12a + B12a2). Your harness worktree starts at
main (which holds v1.99); bring the branch in with `git merge --no-edit ee2ce122`. Never reset.

## Step 0 — the human's condition (D-291 P1). Do this FIRST.
- Check in code (src/ on main: kelp/run, gpu/cuda, gpu/device, step/, any release / resume / checkpoint path) that
  the kinematic (movement) step is the ONLY writer of the OUTSIDE status (KelpStatus OUTSIDE) on the device and on the
  CPU path.
- List every write site of OUTSIDE (file:line) with one line each.
- If any other path can set OUTSIDE (release, resume, checkpoint read, the host retirement, a tracer kernel...):
  STOP, commit nothing new, and report the list. Do not build.

## Goal (only if step 0 passes)
1. **Option B.**
   - device_step launches the UNCHANGED production step kernel, then the biology kernel on the same stream (BS6,
     IF5 (2)), when bio_hook is a BiologyLaunch. With bio_hook=None nothing changes (BS14).
   - The biology kernel runs B per BS6 (2)-(4): ALIVE and not RETIRED; the invariant "OUTSIDE and 1 ≤ bio_stage ≤ 3 →
     stage 0, cause 3"; the state re-derived for B's slots.
   - It writes the capture (VG7, status_before ALIVE).
   - Remove the hooked-variant launch path added in B12a2. Its argument list must fit 4096 B on sm_61 with margin.
     Report the biology kernel's parameter bytes from the compile.
   - TS5: one production launch + one biology launch per step.
2. **P2:** biology calls `libdevice.fmod` (not math.fmod); the bio scan twin declares fmod external (FK11 (1) note).
3. **P3:**
   - Add the device NaN-bits probe of MB3's test idea as a check in your report: float32(NAN64) on this GPU.
   - (i) If the bits are 0x7FC00000, keep the one cvt.rn.f32.f64.
   - (ii) If not: implement the constant store (mov.f32 0f7FC00000) per v1.99 and REPORT. The frozen scan test then
     needs a logged change by the test-engineer, not by you.
4. **P4:** the n_nan_t_steps counter is allocated through device_alloc with tag "biology" (AS4 (1)); BioCapture with
   tag "probe".
   - Leave plan_device_memory itself to P6-B12b (the integration-engineer owns device/_device.py).
   - State in your report the static_bytes entry names and sizes your allocations need, for B12b.
5. **Tests:** `device_kernels()` lists the bio kernels. The existing gpu suite's PTX / IR scans must pass with them
   listed.

## Files you may write
- src/parcels/gpu/bio/_bcore.py, _bio.py;
- src/parcels/gpu/cuda/bio/_biodev.py;
- src/parcels/gpu/cuda/_step.py (device_kernels only);
- src/parcels/gpu/cuda/_devrun.py (device_step's bio_hook branch only).

NOT interfaces.py (the docstring diff is applied by B12b), NOT _kernels.py, NOT kelp/run, kelp/io, device/_device.py.
If you need any of those, stop and report.

## Tests (each with --task P6-B12a3, ORCHESTRA_LOCK_TIMEOUT=21600, one suite at a time)
- `gpu --gpu` (full): must pass as on main (P7). This includes test_g43_ptx_scan with the bio kernels listed.
- biogpu --gpu:
  - test_g65_temperature_bitwise and test_g65_growth_lethal_bitwise must pass, except the known B4 test;
  - test_g65_kernel's scan test must pass;
  - list the rest with their reasons (run path = B12b; B3 / B4 placeholders).
- bio: as in B12a (run-path failures are B12b's).

## Budget / rules / report
- 5 attempts per failure signature. Model: default; if the kernel compile or the bitwise checks stay red after 3
  attempts on one signature, stop and report. The conductor may escalate to opus (section 3).
- One command per Bash call. Edit files with Write / Edit only. Python only via orchestra/bin/run. Never kill a
  process. No `sed -i`, no heredoc scripts.
- A guard refusal means stop and report it to the conductor; never work around it (no other tool, script, heredoc,
  wrapper or agent).
- D-285: contract mismatches are questions in the report.
- Commit on your branch, without co-author trailers.
- Final message (section 8): the branch and commit, the step-0 list, the parameter bytes, the NaN-probe bits, the
  tests with results ids, the questions. The conductor saves it in orchestra/reports/P6-B12a-numerics-engineer.md
  (P6-B12a3 section).
