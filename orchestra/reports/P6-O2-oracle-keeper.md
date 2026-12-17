# P6-O2 / P6-O2b staging fixtures F-T and F-OFF — oracle-keeper (sonnet, medium)
Briefs: briefs/P6-O2-oracle-keeper-t-off.md, briefs/P6-O2b-oracle-keeper-f-off.md · Worktree ~/bench-runs/p6-o2/wt (detached, 09df13ab)

## Result
F-T: BUILT, 4 of 6 self-checks FAIL -> on hold for a contract question (TS2 vs KELP; analysis P6-A1). P6-O2 was stopped
by the API usage limit before reporting; the F-T facts below come from PROVENANCE.json (read by the conductor).
F-OFF: PASS (P6-O2b) — all 40 self-checks PASS ("ALL PASS"). Staging only; no golden, no manifest, no freeze; no guard
refusal.

## F-T ~/data/staging/p6/temperature/ (P6-O2)
temperature_f_t.npz (925,802 B), PROVENANCE.json. 10,120 points (10,000 wet in designed groups + dry 60, outside 20,
below_floor 40), records 0 and 10, KELP sample_field_nemo_cgrid via run-oracle. Self-checks: kelp_equals_independent
_index_expression PASS (0 differ, NaN by bits); rerun_bitwise PASS; wet_points_found_in_wet_element_k_lt_nlev FAIL (68
with k >= nlev_e); values_finite_where_wet FAIL (136 = 68 × 2); wet_k_rule_equals_contract_clip_nlev FAIL (68);
land_handling_recorded FAIL (1 dry point finite: likely a rule-4 cell; expected text wrong). See P6-A1-architect.md.
Generator oracle/p6/p6_fixture_temperature.py (committed as evidence, 8735403c).

## F-OFF ~/data/staging/p6/biology_off/ (P6-O2b; 1,000 MB)
Pre-Phase-6 build at 09df13ab (worktree git diff empty), no [biology], Wc = continuity + fixw (p2lib default config).
Release: W10 10k + 108 F-E starts (ids 10000-10107; column 0 of cases.npz; release_step × 1200 s, two at step 2); N =
10,108. 72 steps of 1200 s, output every 14,400 s. Per device (cpu, cuda) two runs (run1, run2), each with segments A
(straight 0-72), B (0-36 + checkpoint), C (new process, resume 36-72): X_call0.parquet, X_info.json (config text, log
lines, wall, RSS; GPU: device plan, launched kernel names), X_s<step>.npz (bit-exact SoA / Parcels data / pos64 / queue /
clock dumps), B_ckpt.npz; selfcheck.txt; driver_rest.sh. Driver oracle/p6/p6_off_run.py; checker oracle/p6/p6_off_check.py
(fixed once for four false failures: output time column `t`; FREE GPU slots status 0 excluded; checkpoint meta
created_utc; run dir in an INFO line).
Parquet sha256 (first 16 hex; run1 = run2): CPU A 948c8841e0510d6a, B b7f99e9983d20dc7, C 61cc11f80b8b4a47; GPU A
bccfff0a8a415e43, B 567dca3c0a7cb052, C f23d3590000d2f42. Wall / RSS: CPU A 34.5 s / 2,676 MB, B 16.7 s, C 20.1 s; GPU A
51.3 s / 2,540 MB, B 8.2 s, C 10.7 s. GPU dumps 128 MB each (capacity 2.5 M slots).
Self-checks PASS: statuses ⊂ {1, 3, 4} (final occupied: 10,038 status 1, 70 status 3; outputs {1, 3, 4}; no 2 or 5);
resume C == straight A bitwise in every member (CPU and GPU); resumed output rows == straight rows; reruns bit-identical
(all parquet and npz by sha256; checkpoints member-wise except meta created_utc; logs equal after run-dir normalisation;
GPU plan, kernel names / counts equal).
Reference facts: C6 INFO line "KELP path: mesh_path=… w_source=continuity w_surface=fixw on_exhausted=stop mesh_source=file
device=cuda output_mode=async" (CPU: device=cpu output_mode=sync); device plan capacity 2,500,000, per_slot 47 B
(particle_id 8, lon 8, lat 8, z 8, kelp_status 1, failure_reason 1, slot_state 1, elem 4, state 4, launch_list 4) +
reservations output_staging 68 + biology 24 = 139 B; tracers empty. Launched kernels over A: _kelp_step_kernel ×72,
_w_record_kernel ×3, _soa_scatter_kernel ×3 (name table also lists _soa_gather_kernel, not launched). Checkpoint meta
parcels_fork_commit 09df13ab…, parcels_version "unknown".

## Open points for CP2
- VG5a: F-OFF is valid only if src/ has no implementation change between 09df13ab and the final-OK commit (else rebuild).
- BS14 / VG5a wording "only the production kernel runs" vs the helper kernels actually launched (_w_record_kernel,
  _soa_scatter_kernel): wording to check (contract), data are as today.
- GPU statuses: "⊂ {1, 3, 4}" read as occupied slots only (FREE slots carry 0 by design).
- F-E start set choice (column 0 of cases.npz, release_step × 1200 s): the contract left it open.
- No PROVENANCE.md in staging yet: add on the move to golden.
Cost: P6-O2 usage not returned (stopped by the API usage limit); P6-O2b agent usage not returned in the hand-back
notification (recorded as unknown).
