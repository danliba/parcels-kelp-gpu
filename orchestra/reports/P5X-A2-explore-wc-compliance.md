# P5X-A2 — Wc rule compliance audit (Explore, read-only; D-248)

Cost: 225,909 tokens, 73 tool uses, 304 s.
Conductor spot checks, all confirmed:
- `PROVENANCE_month.json` names the variable `W_fixed`;
- KELP `reader.py` l. 743 always calls `nemo_cgrid_w_from_continuity`;
- MERGE_SPEC l. 3689 (CV3) requires residual for every Phase 5 benchmark, soak and gate run.

## Summary
Almost every particle run fails D-248. The only compliant runs are the fork's runs with no config file (continuity +
fixw): case 1 G4.6, G4.7 stress, and the G2.3 user-script runs.

Wc data exists in `/home/danliba/data/golden/p1/fixw/` for both forcing windows:
- `W_2013-10fc_peru.nc`: 31 records, variable `W_fixed`, Peru crop. It covers case 1 w10 (2013-10-01..11), case 2 m31
  and the soak.
- `fixw_20131001_peru.nc`: record 0 only.

There is no Wc under `/home/danliba/data/derived`.

None of the other codes can use Wc today:
- **Stock / WY:** the drivers hard-code `vovecrtz` (`worker.py` l. 36, 125, 241; `case2.py` `_fieldset`
  l. 1136-1139) and have no W argument.
- **KELP:** there is no correction hook. `reader.py` l. 743 always computes continuity W, and KELP's config has only
  `w_positive` and `w_interp`.

## Does not comply
1. Fork case 2 gpu and cpu (G5.6, `case2.py` l. 1871), soak (G5.8, `soak.py` l. 892), G5.9 (`profile_g59.py` l. 433):
   all residual.
2. KELP, every run:
   - `worker.py` `run_kelp` (G0.3, G4.6);
   - `case2.py` `worker_kelp` (G5.6);
   - `golden_kelp.py` p0 goldens (G0.2);
   - `p3_kelp_multistep.py` F-M (G3.2b);
   - `p5_kelp_boundary.py` (G5.7).
3. Stock and WY: every case 1 and case 2 run, the p0 stock goldens (`golden_parcels.py`), and F-O
   (`p3_parcels_schema.py`, schema only).
4. Fork trajectory tests against residual references (multi-day, not per-step):
   - `test_g21_trajectory`;
   - `test_g21c_backend_identity`;
   - `test_g32b_multistep_counts`;
   - `test_g41_trajectory`;
   - `test_g42b_reference_identity`;
   - `test_g51_trajectory_wrap`;
   - `test_g57_boundary_parity`.
5. Fork tests comparing the fork with itself that use residual:
   - the G3.1 / G3.3 runloop tests, including `test_g33_*`;
   - `test_g31b`, `test_g42d`, `test_g42_rerun`, `test_g42_restart`, `test_g42e`;
   - `test_g41_resume`, `test_g41_run_path`;
   - `test_g53` / `_asynclib`;
   - `test_g54_looped_run` (32 days);
   - `test_g32a_rows` / `test_g32a_stock_reader`.
6. The fixtures behind items 4-5: F-C traj / resume / slots / search / edge, F-W, F-B, F-G. Their generators are
   `p4_cpu_reference.py` l. 342, `p5_cpu_wrap.py` l. 118, `p5_cpu_boundary.py` l. 149 and `p5_gpu_ref.py` l. 318.
   - Helpers that set residual: `p2lib.PARITY` l. 48, `_gpulib` l. 208, `_bl.write_cfg`, `_rl` l. 126.

## Exception candidates (per-step, uncorrected reference)
- `test_g21_per_step` (G2.1, one step vs F-P from KELP);
- `test_g41_per_step` (G4.1, one step vs F-C per_step);
- `test_g23_run_config` l. 226 (one step vs F-P);
- `test_g32b_nonfinite` part 1.
- Borderline (3 steps): `test_g32b_edge_counts` (vs F-E from KELP) and `test_g41_edge_codes`.

## Trivially compliant
F-A (`p3_analytic_stock.py`): the W file is all zeros.

## Contract text in conflict (no edits proposed)
- **MERGE_SPEC:**
  - l. 240; l. 1412 (OPEN-3); l. 1521 (W7); l. 1522 (W8); l. 2090; l. 2134; l. 2197 (C3); l. 2199 (C5); l. 3689 (CV3);
  - rows naming continuity + residual: l. 2272, 2324, 2514, 2722-2724, 2748, 2778, 2821, 3032, 3406, 3417, 3431,
    3537, 3829, 3941, 4089.
- **gates.yaml:** l. 585, 661-662, 785-786, 1060.
- **Code:**
  - `case2.py` l. 1200 (KELP docstring), and l. 1284 and l. 1398 ("not matched" lists that treat residual as the
    target);
  - `p2lib.py` l. 48;
  - `_boundarylib.py` l. 49.

## Could not verify
- Whether `nemo_to_sgrid` and the WY fork accept the Wc file as it is (`W_fixed`, with NaN at land and below the
  floor).
- Whether the fork's fixw counts as "the notebook correction" for KELP. P5X-PL1b measures fixw against the notebook
  reference.
- Whether F-A's residual W is zero.
- The internal W of `test_g42d`, `test_g54` and the `_gs1` children, beyond their use of `gpu_run_env` (residual).
