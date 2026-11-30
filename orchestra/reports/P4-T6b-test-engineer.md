# P4-T6b — test-engineer — OPEN-83 (a), OPEN-84 (a) applied; re-frozen in the main checkout (D-150, D-151)

Cost: recorded in STATUS after the gates (kept out of the gated commit).
Frozen 142 files; check OK; tests/MANIFEST.sha256 sha256 f4eae38ea4395e8a170f38277348d13b065f89b09190e3a406bf0c7d82e981d1.
- OPEN-83 (a): tests/contract/gpu/_g43lib.py:83-84 ALLOWED_LIBDEVICE gains "__nv_fabs".
- OPEN-84 (a): test_g43_time_blend.py test_fk4_2 (id unchanged, :156): device_step (in-kernel BLEND, alpha 0.37, start
  p2 start_h000.npz) vs GPU ci.kelp_rk4_step on vel = _blend_record(record_velocity(0), record_velocity(1), 0.37),
  vel_next record 1, forward, dt / dt_to_next from F-C; G.differing on the whole set (no start-element filter); F-C read
  only for alpha, dt, dt_to_next, particle_id (+ their asserts); two non-vacuity asserts; module docstring item (2) updated.
Runs (single file, lock command): test_g43_time_blend.py 7/7 (fk4_2 bit for bit at every particle); test_g43_ptx_scan.py
7/7 (fk11_2 passes with __nv_fabs allowed; fk11_4 self-tests pass). No retries. Guard refused one batched command; re-run
as single commands.
