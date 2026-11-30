# P4-B2d — numerics-engineer — the GPU w_at_seam accepts a float64 w_file_up (OPEN-77 (a), D-142)

**Goal.** Contract v1.5 W9 (MERGE_SPEC :868) and src/parcels/gpu/interfaces.py:294: `w_file_up` is a forcing value,
"float32 (as in the file) or float64, widened exactly once"; the CPU (src/parcels/gpu/_wfield.py) accepts both. P4-B2b
made the GPU `w_at_seam` refuse float64 to satisfy a frozen assertion that the human has now ruled wrong (D-142).
Make the GPU `w_at_seam` (src/parcels/gpu/cuda/_wdev.py and its _step.py binding) accept float64 `w_file_up` and give
results bit-identical to the CPU for it (the float32 path unchanged). Keep every other W9 refusal.
- If a float64 input needs a second kernel signature, add it (literal fastmath=False, lto=False, cache=True; _rn /
  _mathfn helpers; it must pass the G4.3 PTX / IR / source scans).
- Check bit-identity yourself with a scratch script against the CPU for records 0 and 10, FILE x RESIDUAL / FIXW, with
  w_file_up cast to float64.
**Tests.** tests/contract/gpu/test_g41_wfield.py: every test except
test_surface_fix_and_w_at_seam_refuse_wrong_dtypes_and_inconsistent_depths must still pass (that one fails until the
test-engineer drops its float64 w_file_up assertion, P4-T5b; record it). test_g43_ptx_scan.py and test_g43_source_scan.py:
no new failure (OPEN-75 / OPEN-76 still fail). kelpstep test_g23b_no_cuda_import.py 16/16 under the exclusive machine lock.
Commands: single gpu files with
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <files>`
and ORCHESTRA_GPU_LOCK=held for that command only. No full suite (the conductor runs it after the re-freeze). One GPU or
heavy run at a time; never kill processes; no `gates`. Do NOT run tests/contract/gpu/test_g45_jit.py (OPEN-80 pending).
**Files you may write.** Under src/parcels/gpu/cuda/ only (not __init__.py, not interfaces.py).
**Turn plan.** ~30 turns. **Attempt budget.** 5 failing runs per signature.
**Dependencies.** main 9d13c454 (all Phase 4 BUILD merged). Reports: orchestra/reports/P4-B2b-numerics-engineer.md.
**Out of scope.** tests, contracts, other W9 rules.
**Commits.** On your branch. No Co-Authored-By trailer.
**Report.** Final message (ORCHESTRA section 8): commit, branch, the change, the scratch bit-identity numbers, per-file
results. Hand it back exactly once.
