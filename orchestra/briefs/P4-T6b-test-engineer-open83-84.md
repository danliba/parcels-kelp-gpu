# P4-T6b — test-engineer — apply OPEN-83 (a) and OPEN-84 (a); re-freeze in the MAIN checkout (D-150, D-151)

Work in the main checkout /home/danliba/parcels-gpu (not a worktree: verify_manifests freeze acts on the main checkout).
Do not commit; the conductor commits.
1. OPEN-83 (a): tests/contract/gpu/_g43lib.py:83-84 ALLOWED_LIBDEVICE gains "__nv_fabs".
2. OPEN-84 (a): tests/contract/gpu/test_g43_time_blend.py test_fk4_2: compare device_step's first-stage diagnostics
   (u, v, w; in-kernel BLEND at alpha 0.37, start state p2 start_h000.npz) with the GPU parity kelp_rk4_step
   (parcels.gpu.cuda interfaces) on vel = _blend_record(A, B, 0.37) (the CPU blend of W10 records 0 and 1, float64),
   bit for bit at every particle, exactly as D-151 words FK4 (2). Keep the test id. Evidence and the reference recipe:
   orchestra/reports/P4-B4-numerics-engineer.md (scratchpad gpu2.py did experiment (a): 0 differences).
3. Run test_g43_time_blend.py and test_g43_ptx_scan.py once each (single-file command):
   `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
   with ORCHESTRA_GPU_LOCK=held for that command only. Expected: both files pass in full.
4. Re-freeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check` (must include P4-T6a's
   contract edits).
**Files you may write.** _g43lib.py, test_g43_time_blend.py, tests/MANIFEST.sha256 (via freeze).
**Attempt budget.** 3 runs per file. No full suites, no `gates`; never kill processes.
**Report.** Final message: before / after (file:line), run results per test, frozen count, MANIFEST sha256. Hand it back once.
