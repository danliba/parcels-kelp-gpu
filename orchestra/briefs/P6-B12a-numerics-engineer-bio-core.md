# P6-B12a — numerics-engineer — BUILD tasks 1+2, numerics part: the biology modules (temperature sampling, stage / age / length / growth / lethal / death), CPU twin and GPU device functions

Read orchestra/briefs/_phase6.md first. It covers the guard rule and the D-267 / D-273 M5 exceptions, the D-285
MISMATCH RULE, and the host-compute rule D-267 GR.

**Start from** current main (bab8cf92 or later). Your worktree branch is created by the harness.

## Goal
Implement the two Phase 6 implementation modules bound by the stubs:
- `src/parcels/gpu/bio/_bio.py`, bound by `parcels.gpu.bio.interfaces` (`_IMPLEMENTATION_MODULE`, 31 names);
- `src/parcels/gpu/cuda/bio/_biodev.py`, bound by `parcels.gpu.cuda.bio.interfaces` (16 names).

They implement MERGE_SPEC v1.98 Phase 6 rows for BUILD tasks 1 and 2 exactly:
- MB1-MB7 (math mode; CPU twin = device bitwise);
- BS1-BS14 (state, the death block BS4 / BS5 / BS9, stage <= 0 or 4 returns, neutral identity);
- Phase 6 BC1-BC3 (`resolve_biology_table`, `biology_settings_json`, `check_fixed_dt`);
- TS1-TS6 and KD1-KD5 (water-only temperature, failure NaN 0x7FC00000, the time blend of TS3; `build_record_tracer`,
  `sample_temperature`);
- GR1-GR6 (growth, stage transitions);
- LT1-LT6 (the lethal counter; D = 0 instant);
- the BS / BO counts objects (`BiologyCounts`, the `kelp_*` accessors);
- the GPU twins, DeviceBiology, its transfers, DeviceBioTables, BioCapture and BiologyLaunch.

The hooked kernel already exists (`cuda/_kernels.py` `_kelp_step_kernel_hooked` / `hooked_kernel`, BH1-BH7). Your
BiologyLaunch is its `bio_hook`. Change `_kernels.py` only if a BH row requires it, and if so stop and report first.
- **Binding.** Every bound name must exist with the stub's exact signature, dataclass fields and enum members
  (`_bind_implementation`).
- **Later-task names.** The names of later tasks get your own placeholder objects that match the stub and raise
  NotImplementedError: sun (`solar_event_times`, `sun_table`, `upload_sun_table`; B3) and Kz (`KzRecord`,
  `build_kz_record`, `kz_substeps`, `DeviceKzSlot`, `allocate_kz_slots`, `load_kz_record`; B4). Never re-export a stub.
- **Not yours (integration part, P6-B12b, after you):** the run path wiring (kelp/run/_run.py), read_tsw, the device
  plan keyword (gpu/device/_device.py), the output columns (_core/particlefile.py, kelp/io, gpu/stream), checkpoint,
  and the WB1 refusal. Do not touch those files.
- **CPU = GPU bitwise:** no transcendental function in device code or in its CPU twin (MB4). Values that need one are
  host-computed and passed to both paths (D-267 GR).

## Files to read
- MERGE_SPEC.md (main), with line numbers from main bf9067b7 / af2b9ac8 (search by row id):
  - TR1-TR5 ~l. 2625; FK12 ~l. 3319; BH1-BH7;
  - MB1-MB7 ~l. 5401; BS1-BS14 ~l. 5417; Phase 6 BC1-BC3 ~l. 5440 (not Phase 5's BC1-BC13 at ~l. 4041);
  - TS1-TS6 ~l. 5487; KD1-KD5 ~l. 5507; GR1-GR6 ~l. 5528; LT1-LT6 ~l. 5543; BO1-BO8 ~l. 5624 (counts only);
  - VG10 ~l. 5693; the test map ~l. 5695; IF1-IF6 ~l. 5860.
- tolerances.yaml / gates.yaml group P6.
- The stubs src/parcels/gpu/bio/interfaces.py and src/parcels/gpu/cuda/bio/interfaces.py.
- src/parcels/gpu/cuda/_kernels.py l. 126-391; src/parcels/gpu/cuda/_nemo.py (`_find`, `_interp`, `_cell_thickness`);
  src/parcels/gpu/rng/.
- DECISIONS D-267 to D-288.

## Files you may write
- src/parcels/gpu/bio/_bio.py (new) and src/parcels/gpu/cuda/bio/_biodev.py (new);
- new private helper modules under those two packages;
- NOT interfaces.py, NOT other src files without stopping to report first.

## Tests that must pass on your branch
Use `--task P6-B12a` and ORCHESTRA_LOCK_TIMEOUT=21600; run one suite at a time, when your code is complete.
- **bio:**
  - G6.1: test_g61_temperature.py, test_g61_no_land_value.py;
  - G6.2: test_g62_growth.py, test_g62_lethal.py, test_g62_death.py;
  - test_g66_config.py: the tests of resolve_biology_table / biology_settings_json / check_fixed_dt.
- **biogpu (--gpu):** test_g65_temperature_bitwise.py, test_g65_growth_lethal_bitwise.py, test_g65_kernel.py
  (scan, neutral identity; bytes_per_slot may need P6-B12b's plan keyword).
- **G6.10:** test_g610_biology_off.py must still pass.
- **Run-path failures:** tests in these files that fail only because the run path is not wired yet (crash path in
  kelp/run, kelp/io, particlefile or device plan) are P6-B12b's. List them by test id with their crash path. Never
  edit a test.
- The tests are frozen; a test you believe is wrong is a contract question (stop and report).

## Attempt budget, rules
- 5 attempts per failure signature.
- One command per Bash call. Edit files with Write / Edit only. Python only via orchestra/bin/run.
- Never kill a process. Never `sed -i`, no heredoc scripts.
- If a command is refused: stop and report.
- Keep turns for the report. Commit on your branch, with no co-author trailers.

## Out of scope
Tests, contracts, tolerances, interfaces.py, the integration files listed above, B3 / B4 behaviour.

## Report
Final message (ORCHESTRA.md section 8); the conductor saves it as orchestra/reports/P6-B12a-numerics-engineer.md. It
contains:
- the branch name and commit;
- the files;
- the tests run with their results ids;
- the run-path-only failures handed to P6-B12b;
- any contract questions.
