# P5-I1 — integration-engineer (sonnet, high) — backend registry, async writer, forcing identity, case 2 bench

**Status: READY once P5-T4d's freeze is committed (the conductor gives the commit in the spawn prompt).**

**Goal.** v1.78 BUILD split item P5-I1, in a worktree:
1. **parcels.gpu.backend._registry** (new): GridBackend registry and the run loop's switch to it (v1.75 GB1-GB4;
   the selecting string is the backend name "nemo"); `kelp_element_lookup` / `ElementLookup` (GB8; needs a set that
   ran on the KELP path, else ValueError; no CUDA, no side effects). GB4: only the registry imports grid modules.
   parcels.gpu.cuda._nemo is P5-B1's (numerics); until it merges, the registry points at the existing device
   functions; leave a clear hook for P5-B1's factory argument and say how in your report.
2. **parcels.gpu.stream._stream** (new): resolve_output_mode, OutputStats, kelp_output_stats, the asynchronous writer
   with host staging (v1.72 AO1-AO8; AO4: each write, an empty one included, is exactly one
   `pyarrow.parquet.ParquetWriter.write_table` call on that file's writer instance, in output-time order; AO6: a failure
   at any write, the last one included, closes the file and re-raises chained, naming t=); ForcingFileId /
   forcing_file_identity in checkpoints (v1.77 AC12).
3. **AC5** stock-path note in _core/particlefile.py (G3.2d).
4. **bench/:** bench/release_case2.py `draw_case2_starts` (BC2-BC5, with its own unit test under bench/); the case 2
   driver under bench/ with BC7's fields (AC9-AC11); its BC9 counts computed with `kelp_element_lookup` (GB8, single
   definition); bench/cold_read.py (v1.71 DW2 (3)).

**Files to read.**
- orchestra/briefs/_common.md; ORCHESTRA.md section 8 (report template).
- MERGE_SPEC: v1.67-v1.78 (Phase 5 rows), especially v1.68 BC1-BC13, v1.71 DW2, v1.72 AO1-AO8, v1.75 GB1-GB8,
  v1.77 AC5, AC9-AC12, v1.78 interfaces table, "F-B layout" and BUILD split.
- DECISIONS D-162 .. D-179.
- tolerances.yaml P5 / P5a entries; gates.yaml P5, P5a.
- src/parcels/gpu/backend/interfaces.py, src/parcels/gpu/stream/interfaces.py (read only; do not edit).
- src/parcels/kelp/run/_run.py, src/parcels/kelp/io/_io.py, src/parcels/gpu/device/_device.py, _core/particlefile.py,
  bench/.
- Tests (read only): tests/contract/stream/test_g53_*, test_g54_looped_run.py, test_g57_boundary_parity.py,
  _asynclib.py, _looplib.py, _boundarylib.py; kelpstep/test_g21c_*; output/test_g32d_*; runloop/test_g33b_*,
  _forcing.py.

**Files you may write** (worktree only): src/parcels/gpu/backend/_registry.py; src/parcels/gpu/stream/_stream.py (and
private helpers in that package); src/parcels/kelp/run/_run.py; src/parcels/kelp/io/_io.py;
src/parcels/gpu/device/_device.py; src/parcels/_core/particlefile.py (AC5 only); bench/. No interfaces.py, no
src/parcels/gpu/cuda/ (P5-B1 works there in parallel), no tests/, no orchestra/.

**Tests that must pass on your branch** (task id P5-I1):
- suites kelpstep, output, runloop in full (G2.1c, G3.2d, G3.3b included; no new failures).
- stream: test_g53_async_output, test_g53_stock_readable, test_g53_writer_error in full; GB8's checks in
  test_g57_boundary_parity (the ones that do not need F-B); test_g42b_reference_identity (P5-P0's precondition) or,
  if it cannot pass without P5-B1, P4 G4.1 (tests/contract/gpu/test_g41_*) and say so.
- test_g54_looped_run: run once; failures that need P5-B1 (AC7 ledger-only allocations) are listed, not fixed.
  Report the SK7 host RSS drift (R-012: 76.7 MB of 100 MB in the dry run) and anything you did that changes it.
- bench/'s own unit test for draw_case2_starts.
- Expected failures still on P5-B1: G4.3a (AC1 twin options), G4.4a (AC3 direct-reset frees), G5.1 time_interp.

**How to run.** Worktree; `orchestra/bin/run python tests/check.py suite <name> [--gpu] --task P5-I1 [-k ...]` from
the worktree. Stream only via check.py (it takes the locks; do not export ORCHESTRA_GPU_LOCK). Heavy suites one at a
time, at most twice each. P5-B1 runs in parallel: one heavy or GPU run at a time. Never kill processes; no `gates`.
Python only via orchestra/bin/run. If a safety check refuses a command, do not rephrase or split it; stop that step
and report the command and reason.

**Attempt budget.** 5 failing runs per signature. **Dependencies.** main at P5-T4d's freeze commit (given in the
spawn prompt); Phase 4 merged (gate-P4).
**Out of scope.** Device code and kernels (P5-B1); contract, tolerance or test changes (report them as contract
issues; stop if one blocks you).
**Commits.** Commit on your branch. No Co-Authored-By trailer (CLAUDE.md).
**Report.** Final message = section 8 report: commit hash, branch, results files per suite, the per-file stream
results, the SK7 RSS figure, tests left for P5-B1 / P5-B2. The conductor saves it as
orchestra/reports/P5-I1-integration-engineer.md.
