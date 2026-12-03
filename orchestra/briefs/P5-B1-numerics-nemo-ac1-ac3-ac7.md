# P5-B1 — numerics-engineer (sonnet, high) — _nemo module, dispatcher options, ledger-only allocations, context reset

**Status: READY once P5-T4d's freeze is committed (the conductor gives the commit in the spawn prompt). Runs in
parallel with P5-I1. Merged into main only AFTER P5-I1's merge and after the P5-P0 baseline (OPEN-102 (a), D-169 (5));
finish and report the branch, then wait.**

**Goal.** v1.78 BUILD split item P5-B1:
1. **parcels.gpu.cuda._nemo** (GB5): the NEMO device functions moved unchanged from the current cuda modules; the
   kernel factory takes the backend as an argument. Result-neutral: bitwise identity with F-G (G4.2b) and P4 G4.3 on
   the moved module.
2. **AC1:** the dispatcher-options check and the twin's options (the scan twin's fastmath options must match the
   production kernel's; the frozen test test_g43a_dispatcher_options currently fails on this).
3. **AC7:** ledger-only device allocations (every device allocation through the ledger; test_g43a_ledger_scan).
4. **AC3:** the context reset hook; after a direct reset the ledger frees (test_g44a_context_reset, I2-2; the close
   path is numba.cuda.close(), CX5, D-175 (3)).
5. **FW3:** the wrap bracket on the device if not already present (G5.1 time_interp).

**Files to read.** orchestra/briefs/_common.md; ORCHESTRA section 8. MERGE_SPEC v1.70 (RW / FW rows), v1.73-v1.75
(MM1-MM6, GB5, GB6), v1.77 AC1, AC3, AC7; v1.78 BUILD split. DECISIONS D-162 .. D-179. tolerances.yaml P5a.G4.2b,
G4.3a, G4.4a, P5.G5.1. src/parcels/gpu/cuda/ (all), src/parcels/gpu/backend/interfaces.py (read only). Tests (read
only): tests/contract/stream/test_g42b_*, test_g43a_*, test_g44a_*, test_g51_time_interp.py, scripts/g44a_child.py;
tests/contract/gpu/test_g43_*.

**Files you may write** (worktree only): src/parcels/gpu/cuda/ except interfaces.py (new _nemo.py included). Nothing
in backend/, stream/, kelp/, bench/ (P5-I1 works there in parallel); no tests/, no orchestra/. If the registry hook
(P5-I1) is needed to wire the factory argument, keep your side behind a function P5-I1 can call and describe it.

**Tests that must pass on your branch** (task id P5-B1): stream test_g42b_reference_identity, test_g43a_dispatcher_options,
test_g43a_ledger_scan, test_g44a_context_reset, test_g51_time_interp; suite gpu in full (P4 G4.3 on the moved module;
no new failures); kelpstep unaffected. Performance changes (PW4-PW7) are NOT part of this task (MM6; P5-B3 later).

**How to run.** Worktree; `orchestra/bin/run python tests/check.py suite <name> [--gpu] --task P5-B1 [-k ...]`.
Stream only via check.py; do not export ORCHESTRA_GPU_LOCK. One heavy or GPU run at a time (P5-I1 runs in parallel);
never kill processes; no `gates`; Python only via orchestra/bin/run. A refused command is not rephrased or split:
stop that step and report it.

**Attempt budget.** 8 failing runs per signature (numerics). **Dependencies.** main at P5-T4d's freeze commit.
**Out of scope.** Run loop, writer, registry, bench (P5-I1); performance changes; contract, tolerance or test changes
(report; stop if blocking).
**Commits.** On your branch. No Co-Authored-By trailer.
**Report.** Final message = section 8 report: commit, branch, results files, per-file results, how P5-I1's registry
should call the _nemo factory. Saved by the conductor as orchestra/reports/P5-B1-numerics-engineer.md.
