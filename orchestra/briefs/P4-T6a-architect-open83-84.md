# P4-T6a — architect — fold OPEN-83 (a) and OPEN-84 (a) into the contract (D-150)

Date every change "2026-11-30, P4-T6a, D-150"; keep the old text visible; no number, abs, rel or gate value changes.
1. OPEN-84 (a): MERGE_SPEC v1.48 FK4 test idea (2) (:2457) and tolerances.yaml P4.G4.3 time_blend (quantity, reference,
   dataset; around :1774-1800): (2) becomes "alpha = 0.37 between W10 records 0 and 1: the first-stage diagnostics (u, v,
   w) of device_step with the in-kernel BLEND equal the GPU's own parity kelp_rk4_step with vel = _blend_record(A, B,
   0.37) (the CPU-blended field) bit for bit, at every particle; start state p2 start_h000.npz". abs 0, rel 0, exact stay.
   Reason: P4-B4 (orchestra/reports/P4-B4-numerics-engineer.md): the GPU-vs-CPU diagnostics differ only through FK8's cos
   (libdevice vs glibc), which per_step / trajectory cover (M7); FK4's claim is about the blend. F-C blend/start_h000_a037
   is then used only for alpha, dt, dt_to_next (or not at all; say which). Keep v1.65 F-C (2) consistent.
2. OPEN-83 (a): FK11 (2)'s allowed libdevice set and v1.17 M4's list gain __nv_fabs (exact: clears the sign bit, no
   rounding; Python abs() on float64 in the kernels lowers to it).
3. Add rows OPEN-83, OPEN-84 ("decided (a), human 2026-11-30 (D-150)") and a change-log line. Also fix the queued
   clarification (D-144 (2)): FK10's test idea says "the source scan of FK11 (2)"; it is FK11 (3).
4. Append D-151 to orchestra/DECISIONS.md: every change (file:line) and the exact FK4 (2) wording the test-engineer needs.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml, orchestra/DECISIONS.md.
**Report.** Final message: changes with file:line before / after, and D-151. Hand it back exactly once.
