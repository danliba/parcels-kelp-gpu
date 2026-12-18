# P6-B12a2 — numerics-engineer — continue P6-B12a: wire, compile and verify the biology step kernel

Read orchestra/briefs/_phase6.md and orchestra/reports/P6-B12a-numerics-engineer.md first.

**Start from** branch worktree-agent-a64a4843092206823 @ de2ab3a9 (P6-B12a). Your harness worktree starts at main; bring
the branch in with `git merge --no-edit de2ab3a9` (a normal merge). Never reset.

## Goal
1. The conductor approved the two edits outside P6-B12a's file list (a scope extension; the production kernel is not
   changed):
   - (1) `src/parcels/gpu/cuda/_step.py` `device_kernels()` also lists the kernels of `parcels.gpu.cuda.bio._biodev`;
   - (2) `src/parcels/gpu/cuda/_devrun.py` `device_step`: when `bio_hook` is a `BiologyLaunch`, launch
     `_biodev.bio_step_kernel()` with `bio_hook`'s step_i and `bio_launch_args(...)` appended. With `bio_hook=None`
     everything is exactly as today (BS14).
2. Compile and verify `_kelp_step_kernel_bio` and the helper kernels:
   - `test_g65_kernel.py`: the scan (MB1, MB2, MB4), with the fmod question 1 answered by the scan result; and the
     neutral identity once runnable;
   - `test_g65_temperature_bitwise.py` and `test_g65_growth_lethal_bitwise.py` must still pass.
   Fix first-compile problems in your own files.
3. **Leave the n_nan_t_steps counter as it is (outside the ledger).** It is a question for the human (ledger_equals_plan,
   P4.G4.4). Do not change it until the answer comes in a later brief.
4. G6.10's identity failure (the INFO line "KELP path: resumed from checkpoint <path>") is a test question for the
   human. Do not work around it in src/; report its status only.

## Files you may write
src/parcels/gpu/bio/_bcore.py, _bio.py, src/parcels/gpu/cuda/bio/_biodev.py (yours),
src/parcels/gpu/cuda/_step.py (device_kernels only), src/parcels/gpu/cuda/_devrun.py (device_step's bio_hook branch
only). NOT interfaces.py, NOT _kernels.py (stop and report first), NOT the integration files.

## Tests
- Use `--task P6-B12a2` and ORCHESTRA_LOCK_TIMEOUT=21600; one suite at a time.
- biogpu --gpu: test_g65_kernel, test_g65_temperature_bitwise, test_g65_growth_lethal_bitwise, test_g610_biology_off.
- `gpu --gpu` (the existing suite, since you change _devrun.py / _step.py): must pass as on main.
- bio: g61 / g62 / test_g66_config as in P6-B12a. The run-path-only failures stay B12b's; list them.

## Attempt budget, rules
- 5 attempts per failure signature.
- One command per Bash call. Edit files with Write / Edit only. Python only via orchestra/bin/run.
- Never kill a process. No `sed -i`, no heredoc scripts (one was denied in P6-B12a).
- If a command is refused: stop and report. D-285: contract mismatches go in your report as questions.
- Commit on your branch, with no co-author trailers.

## Report
Final message (ORCHESTRA.md section 8); the conductor saves it as orchestra/reports/P6-B12a-numerics-engineer.md
(P6-B12a2 section). It contains:
- the branch and commit;
- the edits;
- the compile and scan result (fmod);
- the tests with their results ids;
- the open questions.
