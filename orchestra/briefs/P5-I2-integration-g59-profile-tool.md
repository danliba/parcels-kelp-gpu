# P5-I2 — integration-engineer — G5.9 profile tool (bench/ only; PW1, OPEN-104 (c) (i))

**Goal.** A bench/ script the perf-runner runs for G5.9 (v1.76 PW1) on P5-P1's commit 4e8eb57e, without any src/
change: `bench/profile_g59.py` (name may differ; say it). For the BC13 probe configuration (layout (a), first N starts
of the BC5 file, all released at t = 0, 72 steps, M31 records 0-1, stop mode, output every 4 h async, fork_gpu, JIT
warm by a discarded warm-up execute, BR3), at N = 100k, 1M, 2M (and layout (b) at 1M), one process per (layout, N), it
writes one JSON with:
1. CUDA-event step-kernel time per step (from `kelp_launch_stats`, as case2.py does) and execute time per step; host
   time per step outside kernels (SB1) = execute per step − sum of kernel event times per step, stated as such.
2. The production step kernel's compiled attributes for the probe's signature, from the dispatcher the run actually
   launched (numba-cuda API: registers per thread, local memory (spill) bytes per thread, shared memory, max threads
   per block; name the API calls), and theoretical occupancy at block 128 from those and the device attributes.
3. Static float64 count n64 per particle-step from PTX (`inspect_asm`; nvdisasm is not installed): count f64 PTX
   instructions by class (add, sub, mul, fma, div, sqrt, cvt, setp, libdevice calls), each loop body once; state the
   counting assumptions. R64 = SMs × float64 units per SM (a stated table by compute capability) × SM clock (nvidia-smi
   during the probe); share_kernel lower bound = N · n64 / (R64 · kernel time per step) at each N; the per-step share
   (kernel + SB1 host time) likewise.
4. Bytes moved per particle-step estimate: SoA columns read / written per step (from the particle set's dtypes and the
   kernel's argument list) + record reads estimated from the stencil (state the stencil), implied bandwidth vs the
   card's peak (stated source). Also the listed-not-evaluated fraction if the launch stats expose it, else "not
   available".
5. The BR4 environment block and fork commit / dirty flag.
Reuse case2.py's worker setup by import where possible; do not change case2.py's behaviour for existing modes. Take
the machine (exclusive) and gpu locks as case2.py does. A bench test (no GPU, or skipped without GPU) for the PTX
counter on a small sample string and the occupancy arithmetic.

**Branch.** From main 4e8eb57e; bench/ only (`git diff 4e8eb57e -- src tests` must stay empty — the perf-runner runs
the tool from your worktree on src identical to P5-P1's commit; the merge into main waits until P5-P1's cold-read pair
is done, D-189). Commit on your branch.
**Smoke.** N = 100k layout (a) only, output under /home/danliba/oracle-scratch/p5i2/; the locks may wait for a gates run.
**Read.** MERGE_SPEC v1.76 PW1 (grep "^| PW1 "), SB1, BR3, BR4, BC13; bench/case2.py, bench/worker.py, bench/README.md;
src/parcels/gpu/device/interfaces.py `kelp_launch_stats`, STEP_KERNEL (read only).
**Files you may write.** bench/profile_g59.py, bench/test_profile_g59.py, bench/README.md (a section).
**Tests.** `orchestra/bin/run python -m pytest bench -q` all pass. **Attempt budget.** 3.
**Out of scope.** src/, tests/, contracts; running the full profile (the perf-runner does it).
**Rules.** Read with the Read tool; one command per Bash call, no chaining; a refused command: stop and report.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-I2-integration-engineer.md.
