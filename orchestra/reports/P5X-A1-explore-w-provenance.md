# P5X-A1 — W provenance audit (Explore, read-only; D-242)

Cost: 138,299 tokens, 65 tool uses, 379 s.
Conductor spot checks (2026-12-13), all confirmed:
- `bench/case2.py` l. 1150 writes `w_source = "continuity"` / `w_surface = "residual"` into kelp_case2.toml;
- `src/parcels/kelp/run/_run.py` l. 166-167 sets the defaults to continuity + fixw;
- `case2_gpu_a_1000_w1.json` records continuity / residual;
- the `bench-runs/fork_gpu` case 1 `run.log` line 1 reads `w_source=continuity w_surface=fixw`;
- `gates.yaml` l. 1060 and MERGE_SPEC C5 (l. 2199) require residual for parity runs;
- `case2.py` l. 565 labels KELP's W "not continuity+residual".

## Result
Every case 2 and soak run of the fork used W from continuity without the surface fix (continuity + residual), by the
contract's parity rule. The case 1 (G4.6) fork runs did not: they used the production default, continuity + fixw.
KELP computes W from continuity with no fix. The WY fork and stock Parcels both read W from the file.

## Contract and defaults (fork)
- **Fields:** `w_source` is `continuity` or `file`; `w_surface` is `residual` or `fixw`. Defined in MERGE_SPEC l. 1522
  (W8) and l. 2196-2199 (C2-C5), and as enums in `src/parcels/gpu/_wfield.py` l. 74, 82.
- **Defaults:** continuity + fixw, in `src/parcels/kelp/run/_run.py` l. 166-167. With no config file the same defaults
  apply (l. 853-864).
- **Parity rule:** C5 and CV3 (MERGE_SPEC l. 2199, l. 3689) require every KELP or benchmark run to set continuity +
  residual explicitly.

## How the fork computes W
- **CPU:** `_build_record` (`_run.py` l. 509-525) calls `w_from_continuity` (`_wfield.py` l. 197-221). For `file` it
  calls `read_tsw(w_file, "vovecrtz")` instead. Then `w_at_seam` (`_wfield.py` l. 407-444) applies `surface_fix` when
  fixw (l. 249-284).
- **GPU:** `load_record` (`src/parcels/gpu/cuda/_devrun.py` l. 210-271) launches `_w_record_kernel`
  (`cuda/_nemo.py` l. 1288-1305):
  - continuity: `w_continuity_record_column` (l. 1116) and `w_mask_column` (l. 1140);
  - file: `w_file_column` (l. 1152);
  - fixw: `surface_fix_record_column_inplace` (l. 1223).
  - The config is passed in at `src/parcels/gpu/device/_device.py` l. 848.
- The KELP path never reads the fieldset's W (MERGE_SPEC l. 3789).

## Table

| Code / run | W source | Surface treatment | Evidence |
|---|---|---|---|
| Fork GPU/CPU, case 2 (G5.6) | continuity | residual | `bench/case2.py` l. 1150; `"w_surface": "residual"` in every `bench-runs/case2/json*` file (written at `case2.py` l. 1010) |
| Fork GPU, soak (G5.8) | continuity | residual | `bench/soak.py` l. 892 |
| Fork, profile_g59 (G5.9) | continuity | residual | reuses case2's launch settings (`profile_g59.py` l. 433) |
| Fork GPU/CPU, case 1 (`bench.py` + `worker.py`, G4.6; also fork_cpu under P2b G0.3) | continuity | fixw (default) | no config set (`bench/bench.py` l. 128-142, `worker.py` l. 87-148, 338-341); `bench-runs/fork_{cpu,gpu}/*/run.log` line 1 reads `w_source=continuity w_surface=fixw` |
| KELP (oracle env) | continuity, positive down | none | `.pixi/envs/oracle/.../kelp/readers/nemo/_vertical.py` l. 118-151; `reader.py` l. 24 ("grid_W is never read") and l. 743 |
| WY GPU (comparison) | file (vovecrtz, sign flipped) | none | `case2.py` l. 618, 438, 640; `worker.py` l. 241, 258; `parcels-wyatt/src/parcels/convert.py` l. 316, 388; `kernels/_advection.py` l. 25 |
| Stock Parcels | file (vovecrtz, sign flipped) | none | `case2.py` l. 742, 762; `worker.py` l. 36, 337; oracle `parcels/convert.py` l. 321-324, 393; `kernels/_advection.py` l. 26 |

## Exceptions
1. **Case 1 fork runs (G4.6 and P2b G0.3 fork_cpu)** used continuity + fixw. This conflicts with the `gates.yaml`
   l. 1060 header and CV3. The case 1 KELP comparison therefore puts the fork with the fix against KELP without it.
   `P4-G4.6-bench-case1.json` does not record the W setting.
2. **Tests that use file W** (all at the field or config level; no trajectory run):
   - `tests/contract/gpu/test_g41_wfield.py` and `test_g41_record_upload.py` (G4.1, all four combinations);
   - `test_g44_plan.py` (G4.4, memory plan only);
   - `wfield/test_g14a_seam_fixw.py` and `test_g14a_dtypes.py` (G1.4a);
   - `kelpstep/test_g21a_forcing_setup.py` (refusal test);
   - `kelpstep/test_g23_run_config.py` (resolver only);
   - P1 G1.3 and the P1 fixw tests.
3. **Tests that use fixw on a run:**
   - `test_g21_forcing.py` (record level only);
   - `test_g23_user_script.py` (the defaults, by design);
   - `test_g32a_schema.py` (a default run);
   - `test_g33_resume.py`;
   - `test_g31b_builtin_lifetime.py` (resolver).
4. **Wrong label:** `case2.py` l. 565 `not_matched_vs_bc1` says KELP's W is "not continuity+residual", and
   `P5-G5.6-bench-case2.md` l. 271 says "not confirmed". KELP's source shows that it is continuity + residual.

## Not verified
- Whether the wyatt fork moves W to the GPU (traced only as far as `UVW`).
- Whether earlier case 1 JSONs under `orchestra/perf/P2b` or P0 came from runs in a different environment.
- The per-test configs of every test file.
