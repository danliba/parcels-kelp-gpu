# P4-T5c — test-engineer — OPEN-82: the IR scan sees quoted libdevice symbols; re-freeze (D-146)

**Where.** Your own worktree (the conductor's gpu suite runs in the main checkout). Commit there; the conductor merges.
**Goal.**
1. tests/contract/gpu/_g43lib.py:99: `re.findall(r"@(__nv_\w+)", ir)` -> `re.findall(r'@"?(__nv_\w+)"?', ir)`.
2. tests/contract/gpu/test_g43_ptx_scan.py test_fk11_4 (:171-172): drop the quote stripping (comment and `re.sub`); call
   `S.ir_findings(ir)` directly. Remove `import re` (:13) only if nothing else uses it.
3. Run test_g43_ptx_scan.py once (single-file lock command below). Expected: test_fk11_4 passes. If test_fk11_2 (the
   production IR scan) fails, it is a REAL FINDING (human, D-146): do not change anything to make it pass; report for
   each finding the kernel name, signature and the libdevice symbol from the failure message.
4. Re-freeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check`. Commit (tests only, no
   Co-Authored-By trailer).
Single gpu file:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider tests/contract/gpu/test_g43_ptx_scan.py`
with ORCHESTRA_GPU_LOCK=held for that command only. Wait for the lock (a full gpu suite and P4-B4 may hold it); never kill
processes; no full suites; no `gates`.
**Files you may write.** tests/contract/gpu/_g43lib.py, tests/contract/gpu/test_g43_ptx_scan.py, tests/MANIFEST.sha256.
**Attempt budget.** 3 runs. **Turn plan.** ~15 turns.
**Report.** Final message: commit, before / after (file:line), the run result per test of the file (and any findings
with kernel / signature / symbol), frozen count and MANIFEST sha256. Hand it back exactly once.
