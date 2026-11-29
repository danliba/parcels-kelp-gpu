# P4-B1 — numerics-engineer (sonnet, high) — CPU RNG twin (v1.52)

**Goal.** Implement `src/parcels/gpu/rng/_cpu.py` (module `parcels.gpu.rng._cpu`, bound by
src/parcels/gpu/rng/interfaces.py `_IMPLEMENTATION_MODULE`). It provides every name of that interfaces file's
`_CONTRACT_NAMES` with the contracted signatures:
- `rng_hash`, `rng_uniforms`, `rng_normals`, and any others listed there;
- the CPU twin of KELP's counter-based RNG, bit for bit against fixture F-R (P4.G4.2 rng_cpu);
- the uint64 discipline of RG3, and the int64-key refusal of RG1.

No CUDA: the module must not import numba.cuda or parcels.gpu.cuda (CX1). The GPU twin is P4-B2's work, not yours.

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
- MERGE_SPEC:
  - v1.15 (G1-G6);
  - v1.52 RG1-RG7, with RG3 as amended by D-126 / D-127 (OPEN-72 (b));
  - v1.65 F-R;
  - RR2;
  - DM6, CX1.
- tolerances.yaml P4.G4.2 rng_cpu.
- src/parcels/gpu/rng/interfaces.py.
- tests/contract/gpu/test_g42_rng.py and its helpers (read only).
- Fixture: /home/danliba/data/golden/p4/kelp_rng/ (F-R; see PROVENANCE.json; read only).

**Files you may write.** src/parcels/gpu/rng/_cpu.py (new), in your worktree. Nothing else; no interfaces.py edits.

**Checks you run** (in your worktree, through orchestra/bin/run, task id P4-B1):
- `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider tests/contract/gpu/test_g42_rng.py`
  with ORCHESTRA_GPU_LOCK=held for that command only.
- Expected: the CPU tests pass. These are:
  - the fixture check;
  - rr2_1;
  - rr2_5 on its CPU part;
  - rg1 on the CPU build, if parametrised.
- The GPU tests (rr2_2, rr2_3, the GPU part of rr2_4, rg5, bh5 if GPU) still fail on the parcels.gpu.cuda stubs. That
  is expected; list them.
- `orchestra/bin/run python -c "import parcels.gpu.rng, sys; print('numba.cuda' in sys.modules)"` -> False.

The machine is shared with P4-I1a, which runs heavy CPU suites:
- one heavy run at a time, under the lock;
- while a heavy run waits for the machine lock, start no light runs (D-117).

**Contract sections.** v1.15, v1.52, v1.65 F-R, RR2, DM6, CX1.
**Tests that must pass.** The CPU tests of tests/contract/gpu/test_g42_rng.py, as above.
**Attempt budget.** 5 failing runs per signature.
**Dependencies.** main f64048a0 (P4-T4g/T4h, final freeze).
**Out of scope.**
- device code;
- any other gpu/ file;
- tests/, contracts, environment.

**Commits.** Commit on your branch. No Co-Authored-By trailer (CLAUDE.md).
**Report.** Your final message is the report (ORCHESTRA section 8 template). Include the commit hash, the branch name,
and the per-test results. The conductor saves it as orchestra/reports/P4-B1-numerics-engineer.md.
