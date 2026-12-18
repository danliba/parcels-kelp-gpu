# P6-B12a numerics-engineer report: biology core (CPU done, GPU twins done; bio step kernel not yet compiled) — STOPPED for a decision
Brief: briefs/P6-B12a-numerics-engineer-bio-core.md · Saved by the conductor (condensed).
Branch worktree-agent-a64a4843092206823: commits 464f8076 (CPU side) and de2ab3a9 (GPU side). Worktree
.claude/worktrees/agent-a64a4843092206823, clean.

## Files (all new)
- **gpu/bio/_bcore.py:** the plain-Python source of B, shared by CPU and GPU; the one order of operations.
- **gpu/bio/_bio.py:**
  - CPU njit build; settings, BC1-BC3, constants, BiologySoA, tracer, bio_step_scalars, CPU twins, accessors;
  - non-contract helpers bio_apply_counted and BiologyRunState;
  - B3 / B4 names are placeholders raising NotImplementedError.
- **gpu/cuda/bio/_biodev.py:**
  - the same B source through cuda.jit (fastmath off; the _rn helpers; fabs / fmod from libdevice);
  - DeviceBiology, transfers, tables, BioCapture, BiologyLaunch, the GPU twins;
  - lazy kernels _kelp_step_kernel_bio, _bio_sample_kernel, _bio_apply_kernel, _bio_exit_kernel;
  - B3 / B4 placeholders.
- Both bindings import cleanly.

## Tests (--task P6-B12a)
- **bio** (g61, g62, test_g66_config): 144 passed, 12 failed, 1 error. All failures are the run path ("unknown key
  'biology'" in _run.py, B12b):
  - test_g61_temperature::test_ts4_dry_ring_and_rule_4_larvae_over_3_steps;
  - the 5 ts1 tests of test_g61_temperature_config;
  - 6 bc2 / bc3 tests of test_g66_config;
  - the ERROR test_g62_no_land_value_run::test_no_land_value_run_coast_bottom.
- **biogpu --gpu:**
  - test_g65_temperature_bitwise + test_g65_growth_lethal_bitwise: 27 passed, 1 failed. The failure,
    test_combined_all_processes_bitwise, needs kz_substeps (B4).
  - test_g65_kernel: the source scan passes. The rest need the bio kernel in device_kernels(), the plan keyword (B12b)
    or the run path.
  - test_g610_biology_off: 3 passed, 2 failed (identity cpu / cuda). The only difference is the INFO line "KELP path:
    resumed from checkpoint <path>", which embeds the checkpoint path: a tmp path vs the fixture's staging path.

## Decisions asked
- Two edits outside the file list:
  - (1) cuda/_step.py device_kernels() lists the _biodev kernels;
  - (2) cuda/_devrun.py device_step launches _biodev.bio_step_kernel() when bio_hook is a BiologyLaunch, passing its
    step_i and the biology argument block.
- **Contract questions:**
  1. fmod in the PTX scan (testable after edit 1).
  2. Clock-mode migration and the constant-Kz walk are built inside B because test_lt3 / test_bs2 need them;
     astronomical with dz_max > 0 (B3) and Kz file mode (B4) raise NotImplementedError.
  3. BH4 vs BS6 (the argument list).
  4. The n_nan_t_steps device counter (8 B) is allocated OUTSIDE the ledger.
  5. Run-state convention for B12b: pset._kelp.bio = BiologyRunState.
  6. The TS4 failure state skips growth / stage / lethal.
  7. Empty tables are padded to one element (device_alloc refuses size 0).
- Process: one auto-mode denial of a heredoc python3 edit script; redone with the Edit tool, not retried.

## Conductor readings
- Q3: no conflict. BH4 forbids extending the PRODUCTION kernel's arguments and lets Phase 6 extend the hook's. BS6 gives
  the hooked variant a biology block and keeps the production kernel unchanged. The engineer follows BS6.
- Q6: TS4 states it ("the step does no growth (GR1 skipped) and leaves bio_out_steps unchanged (LT2 skipped)"). The
  engineer is right.
- Q2: accepted as scope (the frozen tests need it). The rest of B3 / B4 comes with those tasks.
- Q5: goes into the B12b brief.
- Edits (1) and (2): approved as a scope extension within cuda/ (they launch the BS6 hooked variant through
  device_step's existing bio_hook argument; the production kernel is unchanged). Continued as P6-B12a2.
- To the human:
  - Q4 (ledger; gate P4.G4.4 ledger_equals_plan);
  - the G6.10 INFO-line path (a frozen-test defect that fails on every build; verified: the F-OFF C_info.json lines
    hold the staging B_ckpt.npz path, and info_problems compares "KELP path:" lines verbatim).

Cost: 205,512 tokens, 122 tool uses, 1,742.3 s (agent usage).
