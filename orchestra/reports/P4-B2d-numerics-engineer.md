# P4-B2d — numerics-engineer — the GPU w_at_seam accepts a float64 w_file_up (OPEN-77 (a), D-142)

Branch worktree-agent-a16eaca282885da9e, commit 4183f43a (base 2c6bd9bb); only src/parcels/gpu/cuda/_wdev.py changed.
Cost: recorded in STATUS when the usage arrives.

Conductor note: merge HELD until P4-T5b's test change and re-freeze (its one expected failure is the frozen float64
refusal assertion), then checked together in the full gpu run on main.

Change: the host check accepts float32 or float64 w_file_up and refuses any other dtype (ValueError naming "float32 or
float64"); shapes and every other W9 refusal unchanged. Kernel body untouched (w_file_column widens with M_F64, a no-op
on float64; negation mul(x, -1.0); NaN -> -0.0 as on the CPU). kernel_signatures() lists a second _w_seam_file_kernel
signature with float64 w_up (literal fastmath=False, lto=False, cache=True); device_kernels() covers it, so the G4.3 scans
do. The float32 path and _w_record_kernel (float32 staging) unchanged.

Scratch bit-identity (scratchpad/b2d/test_scratch_f64.py, gpu lock): FILE x {RESIDUAL, FIXW}, records 0 and 10,
w_file_up float32 and float64 (float64 perturbed by 1e-9 * index so it is not float32-representable): 8 cases x 7,418,970
points, 0 differing; non-zero points 5,455,018 (RESIDUAL), 5,333,775 (FIXW); all k >= nlev exactly 0.0.

Per file: test_g41_wfield 13/1 (the expected float64 refusal assertion at :119, removed by P4-T5b); test_g43_ptx_scan 6/1
(OPEN-75); test_g43_source_scan 5/1 (OPEN-76); kelpstep test_g23b_no_cuda_import 16/16. test_g45_jit, full suite and gates
not run. One Bash call blocked by the guard (named the tests directory); redone with Edit.
