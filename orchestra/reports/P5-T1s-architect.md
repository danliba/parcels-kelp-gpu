# P5-T1s built-in GPU lifetime proposal (D-199) + PW10 — architect — DONE (proposed, pending human)
Brief: briefs/P5-T1s-architect-gpu-lifetime.md · Attempt 1 cut off by the usage limit (no edits); attempt 2:
Cost: 316,558 tokens, 100 tool uses, 999 s (from the agent's returned usage). YAML parse OK (conductor, parse.py use 9).
- MERGE_SPEC v1.79 "Contract v1 proposal (P5-T1s)": F1-F6, BL1-BL11 (built-in lifetime), PW10 (vectorised
  release-desync warning), "On approval" list (SL1 / OPEN-34, SL7, HD2 new sync point (vii), SB1 (ii)),
  OPEN-110..OPEN-115; tolerances.yaml / gates.yaml group P5b (G2.3c kelpstep, G3.1b runloop, G4.2d stream gpu).
- Mechanism (OPEN-110 (a)): KelpRunConfig.lifetime_s (TOML, off by default); retirement step r + K_T − 1, K_T =
  smallest k with k·|dt| >= T, known at release; host marks slots RETIRED after that step's kernel, 1 B per retired
  slot uploaded; no device code change; bitwise identical to the Python Lifetime kernel (rows, codes, deletion step,
  slots, sweeps, restarts) on CPU and GPU. Estimate ≈ 3x faster soak execute (not measured).
- Recommended: OPEN-110 (a) host schedule; OPEN-111 (a) KelpRunConfig.lifetime_s; OPEN-112 (a) |dt| for backward runs;
  OPEN-113 (a) Phase 5 gate group P5b, integration-engineer, judged by identity + PW3 gates (not BC13); OPEN-114 (a)
  PW10 own row with stock parity gate G2.3c, after PW5; OPEN-115 (a) a 32-day profiled run first, then decide G5.8
  re-run. Proposed order: PW5, PW10, built-in lifetime, PW9, PW6, PW4, PW7.
- Noticed: PW9 candidate in the same profile: `_check_transfer` (src/parcels/gpu/device/_device.py) calls np.unique on
  the slot list in each per-step D2H: 892.6 s of soa_to_host's 941.6 s (_unique_hash 854.4 s, ≈ 42 % of execute);
  fits PW9 as written (GPU run-path host code), independent of the built-in. bench/soak.py needs a deletion record
  from the schedule before a soak with the built-in (BL9).
