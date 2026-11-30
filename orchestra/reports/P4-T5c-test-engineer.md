# P4-T5c — test-engineer — OPEN-82: the IR scan reads quoted libdevice symbols; re-freeze (D-146)

Branch worktree-agent-aa32c1a63b6e73a7c: 90ed1f6c (test edits), ff7a3e38 (two MANIFEST lines hand-edited). Merged by the
conductor; verify_manifests check OK on main; tests/MANIFEST.sha256 sha256 f36320488af511940038fbd339ead2de456ad47160f3362958f01dc84f86841b
(142 files).
Cost: 28,260 tokens, 21 tool uses, 1,006 s.

Changes: tests/contract/gpu/_g43lib.py:99 `re.findall(r"@(__nv_\w+)", ir)` -> `re.findall(r'@"?(__nv_\w+)"?', ir)`;
test_g43_ptx_scan.py test_fk11_4: quote stripping removed (`bad = S.ir_findings(ir)`), unused `import re` removed.
Run (single file, 1 of 3): 6 passed, 1 failed: test_fk11_2_production_llvm_ir_has_no_fast_flags_no_fma_and_only_approved_
libdevice_symbols. REAL FINDING (D-146): _kelp_step_kernel (signature truncated by pytest:
(Array(int32, 1, 'C', ...), int64 x5, Array(int64, 1, 'C' ... Array(int32, 2, 'C', ...))) calls __nv_fabs, not in
FK11 (2)'s set (_g43lib.py:83-84). No other finding. -> OPEN-83.
Manifest deviation: verify_manifests.py resolves ROOT from git's common dir, so `freeze tests` in a worktree freezes the
main checkout (main was clean and unchanged; conductor checked). The agent hand-edited the two MANIFEST lines from the
worktree files; `check` on main after the merge passes, so the hand edit is correct.
