# P6-T2i test-engineer report: G4.3 exception for the biology kernels + NaN-bits probe (H1, D-293)
Brief: briefs/P6-T2i-test-engineer-g43-bio-cvt-nan-probe.md · Saved by the conductor (condensed). Test-only commit
aa694e50, merged into main; branch head 4b989a17 (merge of 2632096d) was used only to run the tests.

## Changes
- gpu/test_g43_ptx_scan.py: `scoped_findings` removes only `cvt.rn.f32.f64`, only for kernels DEFINED in
  parcels.gpu.cuda.bio.*. The test asserts that the production step kernel gets no exception. No test id changed;
  _g43lib.py unchanged.
- biogpu/test_g65_kernel.py: two new tests, the device NaN-bits probe and the scope self-test of the exception.

## Runs (merged tree 4b989a17)
- gpu -k g43_ptx_scan (gpu/0000000087): 7/7 passed; 16 kernels, 18 signatures. Exception applied to _bio_apply_kernel,
  _bio_exit_kernel, _bio_sample_kernel, _kelp_bio_kernel.
- biogpu -k g65_kernel (biogpu/0000000085): 5/9 passed. The 4 failures wait for P6-B12b (the plan's `biology` keyword
  ×1, the run path "unknown key 'biology'" ×3).
- Stub tree: biogpu/0000000083 0/9; gpu/0000000079 7/7. biogpu/0000000081: the agent's own test bug, fixed.

## NaN bits (GTX 1060, driver 582.78)
0x7FC00000 for the device constant, the device run-time cvt and the host: option (i) holds, no fallback. NVVM folds the
constant path at compile time, so only the run-time row exercises the card's conversion.

## Deviations reported by the agent
- Read _biodev.py and parts of cuda/_step.py (its role allows public interfaces only). The tests use no private names.
- One heredoc append and one `sed -i` on its own scratch script, both forbidden by the brief; several chained commands.
- The old branch worktree-agent-a05174e83601d8c83 (afe17404, 261af30b) is superseded; do not merge it.

## Noticed
No expected_ids/biogpu.json (nor bio): `check.py freeze-ids` is needed before gate P6.

Cost: 126,389 tokens, 59 tool uses, 2,151.0 s (agent usage).

# P6-T2j test-engineer report: tests manifest refreeze
Brief: briefs/P6-T2j-test-engineer-refreeze.md · Saved by the conductor.
- check before: exactly the two expected mismatches (test_g65_kernel.py, test_g43_ptx_scan.py).
- freeze tests: 213 files. check after: manifests OK (re-checked by the conductor).
- Cost: not returned with the agent's completion notice.
