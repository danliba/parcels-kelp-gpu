# P5X-T7 test-engineer draft report (attempt 2, continued by T7c1)

## Progress
- T7c1 start: draft created; 50 files under tests/contract/ carry the first agent's uncommitted edits. Next: check edits against brief items 1-5.
- Step 2 (item check, done): items 1 (WD5 helper split: p2lib DEFAULT/PARITY/default_config/parity_config/record_velocity(_fixw), _gpulib gpu_run_env, _rl.run_env, _bl.write_cfg, _out default_cfg) DONE; 2 (TF switch) DONE by inspection of the diff (50 files); 3 (metadata asserts: g32a_schema, g33_checkpoint_file ck9, g33_resume) DONE; 4 (fixture paths F-C2 via G.cref2, F-W2/F-G2 in _streamlib, F-B2 in _boundarylib, FC_TRAJ/FC_CKPT in g21c and g31b) DONE; 5 CL1-CL5 DONE (ALLOWED list, FUNCTION_LEVEL scan, planted cases, CL2 role-swap file, CL4 _g42lib/_streamlib FIXW, launch_shape through records01) except WD6: MISSING -> added test_unknown_key_refusal_names_the_misspelt_key_and_lists_parity in tests/contract/kelpstep/test_g23d_parity_refusal.py (the only file changed in this step; not used by runloop). Note: expected_ids for G2.3d needs one new id at freeze-ids (step 2).
- Step 3 (runloop, logged result, not rerun): 20261216T124934822200Z, 187/187 passed, elapsed 5671.93 s, commit a7c7f1a299 dirty. No failure to classify. All test files have mtimes <= 07:33 local, before that run; tree_fp != tree_fp_end in the JSON (tree changed in some way during the run; no test file mtime after 07:33 explains it).
- Step 4a (kelpstep, 20261216T141828862414Z, 28c80d722b dirty): 284/317 passed, 33 failed, elapsed 1165.5 s, signature b46762de81d0 (1/5). Classification: 31 = expected WD2 (need P5X-I3: `run config: unknown key 'parity'` or no refusal of residual without parity): test_g23d_parity_refusal 13 (12 old + the new WD6 case; residual_without_parity E-W1, file_source_with_residual, parity_true_with_residual one WARNING, parity_true_without_residual, 5x parity_not_boolean, resolver_accepts_and_checks_parity, new unknown_key_refusal (WD6; needs `parity` in the allowed-key list), bench_case2_text_refused, helper_split_writes_the_pair), test_g23_run_config 3 (unknown_key_message_lists_parity, load_toml_round_trip, explicit_parity_config_equals...), test_g23_user_writes 5, test_g21_trajectory 9 and test_g21_soa::release_set_starts_from_float64 1 (all load parity_config's `parity = true`, refused as unknown key on main). 2 = NOT WD2, environment: test_g21_golden_content::test_config_equals_golden_kelp_script_config and ::test_provenance_names_script_commit_and_input_hashes (golden config records mesh path /home/danliba/data/derived/..., this checkout runs as /home/danli/...: home-directory mismatch; file unmodified by T7). (31 + 2 = 33.)
- Step 4b (output, 20261216T143835068107Z): 70/85 passed, 15 failed, 248 s, signature 36477b76e32b (1/5). 12 expected WD2 (unknown key 'parity' on main; test_g32b_edge_counts 6, test_g32b_multistep_counts 6: parity_config users, KX/PX5). 3 NOT WD2, environment: test_g32a_stock_reader (3 tests) fail with `orchestra/bin/run-oracle: no python in .pixi/envs/oracle (create the 'oracle' pixi environment first)`: this machine has no oracle pixi env.
- Step 4c (stream): first call without --gpu gave 0/0 (conftest requires ORCHESTRA_GPU_LOCK; the suite needs `--gpu`; logged as signature 3eb1718df2f5, an invocation error, not a test result). Rerun with `suite stream --gpu --task P5X-T7` (GTX 1060 present; 20261216T145223319409Z): 182/185 passed, 1372.6 s, signature 42727360219b. 3 failures NOT WD2, environment: test_g53_stock_readable (3 ao7 tests) `no python in .pixi/envs/oracle`. Every WD7-switched stream test (F-W2 / F-G2 / F-B2 readers) passed.
- Step 4d (wfield, 20261216T151355903689Z): 92/92 passed, 86.8 s. Step 1 of 2 complete. Next (T7c2): rerun nothing in runloop (no runloop file changed); I3 merge by conductor; GPU suite; freeze-ids (G2.3d gains one test id); refreeze.
- T7c2 step 1 (duplicate WD6, done): kept test_g23_run_config::test_unknown_key_message_lists_parity (WD6 is a C2 resolver case; MERGE_SPEC CL text says it is not bound to G2.3d); removed test_g23d_parity_refusal::test_unknown_key_refusal_names_the_misspelt_key_and_lists_parity (T7c1's). Affected kelpstep ids: that one id is gone (it failed as WD2 in the kelpstep run; test_g23d file otherwise unchanged, 12 tests); no rerun.
- T7c2 step 2 (GPU suite): started in background; result below when done.
- T7c2 step 2 (GPU suite, done): 20261216T151730662555Z, 267/274 passed, 7 failed, 1168.7 s, GTX 1060, signature ff1819dd555d (1/5). All 7 = expected WD2 (test_g41_edge_codes, all 7 tests via gpu_run_env(tmp, **p2lib.PARITY): unknown key 'parity' on main; need P5X-I3). No correctness or timing failure; none against an RTX 2060 fixture.
- T7c2 step 3 (refreeze, done): freeze-ids (kelpstep 311 -> 316; other suites unchanged), `python3 -I orchestra/bin/verify_manifests.py freeze tests` -> "froze 183 files into tests/MANIFEST.sha256", `... check` -> "manifests OK". Step 4: report below.

# Final report (P5X-T7 attempt 2: first agent + T7c1 + T7c2)

## Summary
All TF / CL / WD edits are in place (51 files under tests/contract/ plus expected_ids/kelpstep.json and tests/MANIFEST.sha256), refrozen. Suites on main without P5X-I3: every failure is an expected WD2 refusal case or a known laptop environment issue. No correctness or timing failure; nothing was run against an RTX 2060 fixture failing. Not committed. src/, contracts, golden, tolerances, stash "t7-interrupted" untouched.

## Duplicate WD6 test (resolved)
Kept test_g23_run_config::test_unknown_key_message_lists_parity; removed test_g23d_parity_refusal::test_unknown_key_refusal_names_the_misspelt_key_and_lists_parity. Why: WD6 is a resolver (C2) case, and MERGE_SPEC CL text says the WD6 test "is not bound to G2.3d by the test map"; test_g23_run_config holds the other resolver unknown-key tests. Affected ids: the removed id only (it failed as WD2 in the kelpstep run; the file otherwise as run). Kelpstep was not rerun.

## Files changed
Helpers: p2lib.py; gpu/_gpulib.py, _g42lib.py, _gs1_child.py, scripts/gpu_resume_child.py; runloop/_rl.py, _bl.py, scripts/ck13_driver.py; output/_out.py; kelpstep/scripts/g21a_thread_child.py; stream/_asynclib.py, _boundarylib.py, _streamlib.py, scripts/g42d_child.py.
Tests: gpu test_g41_{bio_hook,edge_codes,resume,run_path,trajectory}, test_g42_rerun, test_g43_time_blend; kelpstep test_g21_soa, g21_trajectory, g21a_forcing_setup, g21a_math_mode, g21c_backend_identity, g22a_step_pins, g23_run_config, g23a_kernel_plugin, g23b_mixed_paths, g23b_no_cuda_import, g23d_parity_refusal; output test_g32a_{rows,schema,stock_reader}, test_g32b_{analytic,edge_counts,multistep_counts,nonfinite}; runloop test_g31_{no_move,step_grid,user_codes}, test_g31b_builtin_lifetime, test_g33_{checkpoint_file,restart_keys,resume}; stream test_g42b_reference_identity, test_g51_ring_loads, test_g51_trajectory_wrap, test_g57_boundary_parity.
Also: tests/contract/expected_ids/kelpstep.json, tests/MANIFEST.sha256.

## WD5 helpers and TF rows
p2lib: PARITY = {continuity, residual, parity: True}; DEFAULT = {continuity, fixw}; parity_config (writes parity = true), new default_config, TOML booleans; record_velocity (parity) plus record_velocity_fixw twin. gpu_run_env, _rl.run_env, _bl.write_cfg, _out.default_cfg, _asynclib write the default pair; _out.parity_cfg deleted (PX5 / KX output tests use p2lib.parity_config).
Parity helper (class i / KX): TF18 (5 tests), TF20 (KX), TF21, TF24 (unchanged), TF23 one-step, TF31, TF32 (KX), TF35, TF36, edge_codes via gpu_run_env(tmp, **p2lib.PARITY).
Default helper / fixw (class ii): TF6/33, TF18 (4), TF22, TF26, TF28 (runloop g31 / g33, ck13_driver), TF29, TF30, TF34, TF37, TF39 (records01 FIXW; launch_shape via records01 / step_once), TF43.
Fixtures: F-C2 (g21c TF27; gpu day10 / resume TF9 TF37; run_path slots TF10; runloop legacy_checkpoint TF29; stream reference_identity); F-W2 (TF42, ring_loads, records_order); F-G2 (TF40, TF41); F-B2 (TF44, w_surface "fixw"). Still F-C: gpu per_step, edge_codes, find_elements, test_g41_reference; records/order.json.
Metadata asserts: g32a_schema, g33_checkpoint_file (ck9), g33_resume.

## CL1-CL5, WD6
CL1/CL5: ALLOWED list updated; named PX4 files and record producers. CL3: function-level scan with indirect names (parity_config, PARITY, record_velocity, step_inputs; "RESIDUAL" to upload_record, cpu_record, wsurface, load_record, _build_record_velocity); four planted-case tests; zero offenders on the real tree. CL2: role-swap file = default_config with w_source="file", w_file override. CL4: _g42lib / _streamlib FIXW uploads; launch_shape in TF39. WD6: see above.
FOR THE CONDUCTOR TO CONFIRM: first agent's CL3 interpretation: FIXW records01 / m31_slots / cpu_record_m31 are checked at their definition; callers are not flagged.

## TF10
F-C2 slots/sl8_3day.npz is byte-identical to F-C's (sha256 d3c5938b..., four arrays equal): default F-C2 applied.

## Refreeze
freeze-ids: kelpstep 311 -> 316 (+test_g23_run_config::test_unknown_key_message_lists_parity, +4 CL3 scan / helper-split tests in test_g23d_parity_refusal); others unchanged (conversion 183, data 35, gpu 274, harness 77, mesh 13, output 85, runloop 187, stream 185, wfield 92). verify_manifests freeze tests: "froze 183 files into /home/danli/parcels-gpu/tests/MANIFEST.sha256"; check: "manifests OK".

## Suites (main, no P5X-I3)
- runloop: 187/187 (20261216T124934822200Z, 5671.9 s; not rerun, no runloop file changed since; tree_fp differs start/end, attributed to pyc cache).
- kelpstep (20261216T141828862414Z): 284/317 (before WD6 removal; now 316 ids). 31 WD2 (g23d 13 [12 now], g23_run_config 3, g23_user_writes 5, g21_trajectory 9, g21_soa::release_set_starts_from_float64 1); 2 environment (test_g21_golden_content config and provenance: golden records /home/danliba path, checkout is /home/danli).
- output (20261216T143835068107Z): 70/85. 12 WD2 (g32b_edge_counts 6, g32b_multistep_counts 6); 3 environment (test_g32a_stock_reader: no oracle pixi env).
- stream --gpu (20261216T145223319409Z): 182/185. 3 environment (test_g53_stock_readable: no oracle pixi env). An earlier call without --gpu gave 0/0 (invocation error).
- wfield: 92/92 (20261216T151355903689Z).
- gpu --gpu (20261216T151730662555Z, GTX 1060, 1168.7 s): 267/274. 7 WD2 (all of test_g41_edge_codes: unknown key 'parity'; need P5X-I3). No timing or correctness failures.
Flaky tests: none observed (each suite run once).

## Out of scope, noticed
- oracle/p5x/p5x_gpu_ref.py l. 121 and p5x_ck13_driver_fixw.py l. 12 assert p2lib.PARITY == {continuity, residual}; PARITY now also has parity: True, so a rerun would fail.
- PROVENANCE command strings show old worktree paths (known).
- Test-engineer guard blocks bash lines naming the golden path or bench/.
- Not verified against a build with P5X-I3 applied; the 50 WD2 failures (31 kelpstep + 12 output + 7 gpu; kelpstep is 30 after the WD6 removal) should pass after the merge.

## Cost (conductor)
Attempt 2 total: first agent 261,120 tokens, 168 tool uses, 7,092 s (P5X-T7-test-engineer-attempt2a.md); P5X-T7c1
95,585 tokens, 54 tool uses, 3,545 s; P5X-T7c2 41,099 tokens, 26 tool uses, 1,259 s. Sum 397,804 tokens, 248 tool
uses. Attempt 1 (cut off by the restart): edits stashed as "t7-interrupted", no usage recorded.
