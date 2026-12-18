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

# P6-B12a2 (continuation) — STOPPED: the bio step kernel exceeds the kernel parameter space on sm_61
Brief: briefs/P6-B12a2-numerics-engineer-bio-kernel.md · Branch worktree-agent-ace5d6ca37d0604b4, commit ee2ce122
(merge 6f758b29 of de2ab3a9 + edits).

## Edits
- _step.py device_kernels() lists the _biodev kernels.
- _devrun.py device_step launches _biodev.bio_step_kernel() for a BiologyLaunch; bio_hook=None is unchanged.
- _biodev.py:
  - the plain kernel sources are deleted after use, so the module attributes are the dispatchers (this fixed
    test_pb2_kernel_overload_count);
  - scan_twin_ptx declares fmod as an external device function (the FK11 (1) mechanism of the grid twin);
  - the NVVM log is kept on a failed compile.
- _bcore.py: bio_temp = f32(T) on both branches. The NaN store is cvt.rn.f32.f64 of NAN64 (bits 0x7FC00000), because a
  float32 NaN constant compiles to mov.f32, which is not on FK9's list.

## Blocker
- NVVM: "Formal parameter space overflowed (4914 bytes required, max 4096 bytes allowed)" on the GTX 1060 (sm_61).
  32 KB needs sm_70+ and CUDA 12.1+.
- The skeleton is ~2,922 B. The BS6 biology block is ~1,992 B: 7 columns, 7 tables, 3 record / counter arrays,
  21 scalars, and 14 capture arrays + cap_on, ~792 B.
- A one-off sm_75 compile (diagnostic, not committed) passed the PTX / IR scan with fmod declared external. With
  libdevice's fmod body inlined, the PTX scan reports mul.f64 by 2^54 inside __nv_fmod.

## Tests
- biogpu full: 35 passed, 16 failed, 4 skipped (0000000065):
  - B3 / B4 placeholders: random walk ×6, astronomical migration ×2, the combined test;
  - the test_g65_kernel scan (parameter space), plus plan / run path;
  - the G6.10 INFO-path defect ×2.
- bio (g61 / g62 / g66_config): as in P6-B12a (0000000071).
- gpu full: 271 passed, 3 failed (0000000067):
  - test_g43_ptx_scan FK9 / FK11 (1) and FK11 (2): parameter space;
  - PB2 overload count: fixed by the del; passed when re-run alone (0000000069).
- So edit (1) must not reach main until the kernel fits.

## Questions (D-285)
1. Parameter-space options; all change contract objects (BioCapture / BiologyLaunch / the argument layout):
   - (a) one float64 [14, capacity] capture array (~712 B);
   - (b) one buffer for the 6 tables (~280 B);
   - (c) per-run scalars in a device array (~64 B);
   - (d) a separate capture variant (still ~26 B over the limit);
   - (e) one uint8 arena viewed as typed arrays.

   (a)+(b) gives ~3,922 B (~174 B margin).
2. fmod declared external in the scan twin: acceptable under FK11 (1) / MB4?
3. TS4 / BS8 (4) say the NaN is "a store of the float32 constant, no conversion", but it compiles to mov.f32 (not FK9).
   The engineer now uses one cvt.rn.f32.f64 (MB3), which gives the same bits.
4. Unchanged as instructed: the nan counter outside the ledger; the G6.10 path defect.
5. Guard: a plain `python3 -c` read of an old results file was refused (rule .orchestra-results). Not worked around.
   The file was not needed.

Cost: 130,780 tokens, 71 tool uses, 2,523.8 s (agent usage).

# P6-B12a3 (option B) — built; one frozen-test conflict
Brief: briefs/P6-B12a3-numerics-engineer-option-b.md · Branch worktree-agent-aa1f063319e11bb3c, commit 2632096d (on the
merge a4c3ec32 of ee2ce122).

## Step 0 (the human's D-291 condition): PASSED
OUTSIDE is written only by the kinematic step:
- GPU: _kernels.py:148, 231, 246 (_step_slot);
- CPU twin: step/_cpu.py:468, 522;
- _parity.py:251 only copies back.

No other path writes OUTSIDE:
- _run.py:319 / 348 / 1362 / 1368 / 1396 and _io.py:146 write NOT_RELEASED / ALIVE / 0;
- biology writes DEAD only;
- a checkpoint resume restores saved statuses unchanged, and those slots already have bio_stage 0.

## Built (only _biodev.py, _devrun.py)
- The new _kelp_bio_kernel replaces the hooked variant.
- device_step with a BiologyLaunch launches the unchanged production step kernel, then the biology kernel on the same
  stream and in the same chunks; the args are built before any launch.
- The callable-hook path is untouched.
- libdevice.fmod; fmod external in the scan twin.
- Counter via device_alloc ("biology"); BioCapture "probe".
- Parameter bytes (computed from the signature by the numba ABI): 89 args, 3,528 B, margin 568 B. The sm_61 compile
  succeeds.
- NaN (P3): outcome (i). test_g65_growth_lethal_bitwise asserts every no-water GPU bio_temperature is exactly
  0x7FC00000 and passed (0000000076). A dedicated MB3 probe test would be the test-engineer's.

## Tests
- gpu full (0000000075): 273 passed, 1 failed. test_g43_ptx_scan FK9 / FK11 (1) flags cvt.rn.f32.f64 in the bio kernels
  (Q1). The parameter-space failures are gone.
- biogpu full (0000000076): 36 passed, 15 failed, 4 skipped:
  - bitwise temperature / growth-lethal pass; the g65_kernel scan tests pass;
  - failures: B3 / B4 placeholders ×9, plan keyword ×1 (B12b), run path ×3 (B12b), G6.10 ×2 (branch predates the
    31808617 fix).
- bio full (0000000077): 157 passed, 54 failed, 8 errors:
  - the run path (B12b);
  - B3 / B4 placeholders;
  - tools/recruitment.py missing ×11 (Milestone 2);
  - g66_output errors.
- Not yet launched on a device: no test runs device_step with a BiologyLaunch until B12b.

## For B12b (plan / ledger)
- bio_nan_counter 8;
- the six tables, each at least 1 element (f8, migration_bounds_steps i8);
- bio_sunrise / bio_sunset 24·ny·nx each (zeros until B3);
- bio_kz_nsub_const 4·ny·nx (constant mode);
- columns 24·cap;
- BioCapture "probe".

## Questions
1. Frozen-test conflict (conductor verified):
   - test_g43_ptx_scan (gpu) counts any cvt.rn.f32.f64 in every device_kernels() kernel as a finding;
   - test_g65_kernel requires ≥ 1 such cvt in the bio kernels (MB3's one exception, ALLOWED_CVT);
   - no kernel satisfies both.
2. TS5 "one launch each per step": per chunk when max_chunk is set (one each by default).
3. The capture also skips RETIRED for (3); equivalent under the invariant, not stated in the text.
4. Timings get only the step kernel's events.

Cost: 186,301 tokens, 87 tool uses, 3,182.4 s (agent usage).
