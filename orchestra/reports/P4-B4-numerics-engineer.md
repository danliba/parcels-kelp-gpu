# P4-B4 — numerics-engineer (opus) — time_blend fk4_2 last-bit mismatch (D-145)

No code changed, no commit; worktree agent-ad9baee15278ad6e9 clean at 8d03d5cf.
Cost: recorded in STATUS when the usage arrives.

## Result
Neither the GPU blend path nor the CPU / F-C blend departs from FK4: the in-kernel time blend is bit-identical to
_blend_record. The whole fk4_2 mismatch is cos(lat * DEG2RAD) in the C-grid interpolation's cosl: GPU libdevice __nv_cos
(as FK8 requires) vs CPU glibc cos (Numba np.cos), 1 ulp apart at 190 of the 10,000 start latitudes. FK8 accepts this
("last-bit differences from the CPU libm are the accepted cause of P4.G4.1's ... tolerances (M7)"). FK4 promises
bit-identical FACE values; the first-stage diagnostics also carry the cos-dependent geometry (px, a*, b*, xi, eta, adet),
so fk4_2's expectation (device_step diagnostics == F-C bit for bit) cannot hold under FK8 for any FK4-exact blend.

## Evidence (start_h000, 10,000 alive, start elements agree)
1. CPU kelp_rk4_step with vel = _blend_record(r0, r1, 0.37), vel_next = r1, dt_to_next 86400 == F-C at 10,000 / 10,000
   (u, v, w, lon, lat, z).
2. GPU in-kernel blend is FK4-exact: device_step (float32 ring slots, outer BLEND, add(mul(beta, A), mul(alpha, B)),
   _kernels.py:745) vs GPU parity kelp_rk4_step on the CPU's pre-blended float64 field: 0 differences in u, v, w. Ring slots
   of records 0, 1 equal the CPU records bit for bit (~7.3e6 elements each). FMA variants would change 15-21 % of face
   values and 1,540-2,278 particles; the GPU matches neither.
3. The mismatch exists without a blend: steady record 0 differs at u 60, v 96, w 90; the parity API on the CPU-blended
   field differs at the same u 50, v 96, w 92 as fk4_2. test_g41_per_step passes because it asserts lon / lat / z bitwise;
   its diagnostics are reported only (diag_*_max_abs_diff) and 1-ulp changes vanish in the position roundings.
4. cos is the whole cause: GPU _mathfn.cos(_rn.mul(lat, DEG2RAD)) vs NumPy cos differ at 190 latitudes, max 1 ulp. A pure
   Python port of _cgrid._interp_nemo_cgrid_core reproduces CPU / F-C with NumPy cos (10,000 / 10,000) and the GPU with the
   GPU's cos values (10,000 / 10,000; vs F-C exactly u 50, v 96, w 92). All 109 differing particles are among the 190.
   Example p24 lat -27.735577361: glibc 0.8851048150920171, GPU 0.8851048150920172; u -0.051883229794014045 ->
   -0.05188322979401405. Sizes: u max abs 5.55e-17, rel 5.1e-15 (1-3 ulp, one outlier >= 20 ulp); v 4.16e-17, 7.3e-16
   (1-4 ulp); w 2.71e-20, 5.5e-16 (1-4 ulp).
Code: GPU src/parcels/gpu/cuda/_kernels.py:800 `cosl = M.cos(mul(yp, DEG2RAD))` (math.cos -> __nv_cos); CPU
src/parcels/gpu/step/_cgrid.py:136 `cosl = np.cos(yp * DEG2RAD)` (glibc).

## Options (none applied)
(a) reference fk4_2 against the GPU itself: device_step with in-kernel BLEND vs GPU parity kelp_rk4_step with
    vel = _blend_record(A, B, 0.37); isolates the blend; measured 0 differences at 10,000.
(b) compare to F-C only where GPU cos(lat * DEG2RAD) equals the CPU's (needs a GPU cos probe; 190 excluded).
(c) give the diagnostics the per_step tolerance (conflicts with FK4's "no tolerance is spent", though it is spent on FK8).
fk4_3 (GPU vs GPU) unaffected.
Scripts / data: scratchpad repro_cpu.py, repro_gpu.py, cand_cpu.py, perturb.py, gpu2.py, gpu3.py, gpucos.py, emu.py;
cpu.npz, gpu.npz, cand.npz, gpu2.npz, gpu3.npz, gpucos.npy; logs gpu2.log, gpu3.log, gpucos.log.
