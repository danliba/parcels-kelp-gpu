# P4-B4 — numerics-engineer (OPUS, high; ORCHESTRA section 3 numerics escalation) — time_blend fk4_2 last-bit mismatch (D-145)

**Finding** (orchestra/reports/P4-T5b-test-engineer.md). Now that test_g43_time_blend.py::test_fk4_2 starts from the
correct start state (OPEN-79), the GPU first-stage diagnostics of `device_step` at alpha = 0.37 (W10 records 0, 1) differ
from F-C blend/start_h000_a037.npz in the last bits: u 50, v 96, w 92 of 10,000 particles; max abs 5.6e-17 / 4.2e-17 /
2.7e-20; max rel 5.1e-15 (u). Start elements agree (0 disagreements). Tolerance P4.G4.3 time_blend is exact (abs 0).
Contract v1.48 FK4 (MERGE_SPEC :2457, read it in full) says the device computes each face value where it is read, with the
CPU's roundings in the CPU's order (BLEND: rn(rn(beta*x_A) + rn(alpha*x_B)), `r = beta*x; r += alpha*y`,
src/parcels/kelp/run/_run.py:941-942), so the result must be bit-identical. Single-record per_step is bit-identical
(10,000 / 10,000), so the difference is in the blend path or in the reference.

**Goal: find which side departs from FK4, with evidence.**
1. Reproduce with a scratch script (pass paths as arguments; scratchpad only): CPU `kelp_rk4_step` with
   vel = `_blend_record(A, B, 0.37)` from the p2 start state vs F-C u, v, w (does the CPU reproduce F-C bit for bit?),
   and GPU `device_step` vs that CPU result. Compare at the differing particles.
2. If the GPU departs: find the operand / rounding / order difference (e.g. the blend expression, FMA contraction in the
   PTX of the blend, beta computed differently, float32 widening order, w handled differently) and fix it in
   src/parcels/gpu/cuda/ so fk4_2 passes. Keep everything else passing (per_step, trajectory etc. run in the final suite).
3. If the CPU / F-C reference departs from FK4 (e.g. F-C was produced with an expression other than `_blend_record` as
   FK4 describes, or `_blend_record` does not do what FK4 says): do NOT change tests, fixtures or contracts. Report the
   exact difference (file:line, expression) with numbers; the conductor raises it with the human.
**Files you may write.** Under src/parcels/gpu/cuda/ only (not __init__.py, not interfaces.py).
**Commands.** Single gpu files / scratch GPU scripts under
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python ...`
with ORCHESTRA_GPU_LOCK=held for that command only. At the end (only if you changed code):
`orchestra/bin/run python tests/check.py suite gpu --gpu --task P4-B4` ONCE, and kelpstep test_g23b_no_cuda_import.py
once under the exclusive machine lock. The conductor may be running the gpu suite on main: wait for locks; never kill
processes; no `gates`; keep Python heredocs out of commands naming orchestra/bin paths.
**Turn plan.** Reproduction by ~20; cause by ~45; stop new work by ~70. **Attempt budget.** 5 failing runs per signature.
**Dependencies.** main 14548697 (all merged, tests re-frozen 48bddf92).
**Out of scope.** Tests, fixtures, contracts, integration files.
**Commits.** On your branch. No Co-Authored-By trailer.
**Report.** Final message (ORCHESTRA section 8): which side departs, the evidence (expressions, file:line, per-particle
numbers), the fix or the reference issue, results files. Hand it back exactly once.
