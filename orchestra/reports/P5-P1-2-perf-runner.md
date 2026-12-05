# P5-P1-2 G5.9 profile (PW1) — perf-runner — DONE (report; conductor judgement below)
Brief: briefs/P5-P1-perf-runner.md Part 2 · src 4e8eb57e, tool 07b3a125 (P5-I2 worktree, D-189 (iv))
Cost: 134,625 tokens, 22 tools, 544 s (from the agent's returned usage). Files orchestra/perf/P5-G5.9-profile.md/.json.
- Kernel per step (median): a 100k 20.06 ms, 1M 205.8 ms, 2M 411.0 ms (≈ 205 ns / particle-step); b 1M 215.4 ms.
- SB1 host time per step outside kernels: 45 / 111 / 170 ms (66 / 35 / 29 % of execute); b 1M 112 ms.
- Regs 164, spill 192 B/thread, occupancy 37.5 % at block 128 (register-limited). DRAM ≈ 1 % of peak.
- f64 share lower bounds: kernel 0.43 / 0.48 / 0.49, per step 0.15 / 0.32 / 0.35 (100k / 1M / 2M; SM clock ≈ 1950 MHz).
- Ranking: PW5 (per-cell precompute) > PW6 (register cap / launch config) > PW4 (cell sort) > PW7 (load order). None
  of PW4-PW7 targets SB1.
- Deviation (recorded): the agent edited its own new md once with an inline `python3 -I -c` (not via the run
  wrapper; one table cell and two sentences). Content checked by the conductor.

## Conductor judgement (G5.9 is R; judged here, to the human with the phase report)
1. fma = 1680 in the production PTX vs PW1 (ii)'s "fma expected 0 under MM2": NOT an MM2 violation. MM2 / FK9 forbid
   fma in the parity arithmetic, checked on the scan twin (FK11 (1): libdevice calls replaced by externals, no libdevice
   code in the PTX) and on the production LLVM IR before linking (FK11 (2): no llvm.fma / contract flags; G4.3 PASS in
   gates P4 at ea6d5aee). The production PTX here is after linking, so it contains the bodies of the allowed libdevice
   functions (cos, sin, acos, asin, log, fmod), which use fma internally. The static n64 therefore includes libdevice
   instructions; the f64 share bounds stay lower bounds. PW1 (ii)'s remark applies to a measured per-class count
   (ncu), not available here.
2. Limiting resource: float64 throughput in the kernel (≥ 43-49 % of kernel time by the static bound), then
   register-limited occupancy with spill. Memory bandwidth is not limiting.
3. The largest single lever at 1M-2M is SB1 host time (29-35 % of execute; 66 % at 100k), which no PW4-PW7 change
   addresses. Whether a change targeting it may enter Phase 5 is a contract question -> human.
4. Ranking accepted for P5-B3's order: PW5, PW6, PW4, PW7 (each judged by BC13; PW6's sign is uncertain).
