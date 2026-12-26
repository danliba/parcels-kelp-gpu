# P6-T2i — test-engineer — G4.3 exception for the biology kernels + NaN-bits probe (H1, D-293)

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule). Then read:
- MERGE_SPEC v1.99 rows MB3 (statement AND test idea), FK9, FK11, BS8 (4), P6.G6.5 bio_kernel_scan;
- orchestra/reports/P6-B12a-numerics-engineer.md, section P6-B12a3 (question 1);
- tests/contract/gpu/test_g43_ptx_scan.py, tests/contract/gpu/_g43lib.py, tests/contract/biogpu/test_g65_kernel.py.

## Goal
The human approved H1 (2026-12-26): "approved, scoped to the biology kernels only, plus the dedicated NaN test, logged."
1. **G4.3 scan.** test_fk9_fk11_1_... in test_g43_ptx_scan.py counts every `cvt.rn.f32.f64` as a finding, while G6.5
   requires MB3's one conversion form in the biology kernels.
   - Allow exactly that form (as ALLOWED_CVT in test_g65_kernel.py: `cvt.rn.f32.f64`, no other modifier), and only for
     kernels defined in the biology device module (parcels.gpu.cuda.bio.*).
   - Select them by the defining module, not by a name pattern. Every other kernel, the production step kernel
     included, keeps zero findings of any kind.
   - Do not change `ptx_forbidden` in _g43lib.py. Do not rename or remove a test id (expected_ids/gpu.json is frozen).
   - State the exception, with D-291 P3 / D-293, in the module docstring.
2. **Dedicated NaN-bits probe (MB3 test idea).** Add it to tests/contract/biogpu/test_g65_kernel.py, so that gate
   G6.5's existing test path covers it and gates.yaml needs no edit.
   - Follow MB3's text: a probe kernel using B's bio_temperature store expression and the biology kernel's options
     stores float32(NAN64). Compare the bits read back with 0x7FC00000 and with np.float32(NAN64)'s bits. Record the
     bits seen.
   - If the bits differ, the test fails. Do not implement fallback (ii); stop and report.
3. **Scope self-test**, also in biogpu/test_g65_kernel.py: the exception does not apply to a non-biology kernel, and
   another f64 -> f32 form is still reported for a biology kernel. Reuse the scratch-kernel style of G4.3 FK11 (4).

## Where to work
- NOT in the main checkout: the human is committing there. You have your own harness worktree (from main).
- First commit your test changes on your branch, on top of main. This commit holds test files only.
- Then, to run them against the biology kernels: `git merge --no-edit 2632096d`. Never reset, never push.
- Do NOT freeze the manifest and do NOT touch tests/MANIFEST.sha256. verify_manifests.py always acts on the main
  checkout. The refreeze is a separate step after the conductor has taken your commit into main.

## Files you may write
tests/contract/gpu/test_g43_ptx_scan.py, tests/contract/biogpu/test_g65_kernel.py.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-T2i --gpu`, ORCHESTRA_LOCK_TIMEOUT=21600)
- gpu, `-k g43_ptx_scan`: all pass on the merged worktree.
- biogpu, `-k g65_kernel`: the scan tests, the NaN probe and the scope self-test pass. Failures from B3 / B4
  placeholders or the missing run path (P6-B12b) are allowed; list each with its reason.

## Attempt budget / dependencies / out of scope
- Budget: 3 attempts per failure signature.
- Dependencies: 2632096d, v1.99.
- Out of scope: src/, contracts, gates.yaml, tolerances.yaml, golden data, every other test.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No `sed -i`, no heredoc scripts. Never kill a process.
- A guard refusal means stop and report it to the conductor; never work around it. D-267 / D-273 M5 exceptions as in
  _phase6.md.
- No co-author trailers in commits.
- Final message (section 8) for orchestra/reports/P6-T2i-test-engineer.md: branch, the test-only commit's sha, diff
  summary, results ids, the NaN bits seen, failures with reasons, questions.
