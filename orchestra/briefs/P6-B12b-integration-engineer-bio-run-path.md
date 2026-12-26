# P6-B12b — integration-engineer — biology run path, I/O, plan and checkpoint (BUILD tasks 1+2, integration part)

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule). Then read:
- orchestra/reports/P6-B12a-numerics-engineer.md (all sections; the B12a3 one has the plan / ledger names and sizes);
- orchestra/reports/P6-IF12-architect.md and P6-T1m-architect.md.

**Start from** your harness worktree (main, which has v1.99 and the G6.10 fix). Bring the numerics work in with
`git merge --no-edit 2632096d`. Never reset. Then apply the interface amendments UNCOMMITTED with
`git apply /home/danli/parcels-gpu/orchestra/archive/P6-IF12-stub-b12.diff`.
- This follows the D-205 practice: the conductor commits the diff to main in the merge sequence, so never commit
  interfaces.py.
- Note: the diff includes rng/interfaces.py (a comment) and adds KelpCheckpoint.biology, so `import parcels` fails
  until _io.py matches.

## Goal
Make the biology run work end to end on CPU and GPU for what tasks 1+2 cover:
- water-only temperature;
- growth, stage, lethal, death;
- clock-mode migration and the constant-Kz walk, as already in B;
- B3 / B4 features stay NotImplementedError placeholders.

Contract rows in MERGE_SPEC v1.99:
- **Config:** BC1-BC3 (the `biology` key in resolve_run_config / load_run_config; KelpRunConfig.biology; refusals and
  the C6 INFO line).
- **Temperature input:** TS1-TS5 (read_tsw `variable: str`; the temperature file and its checks; T as a ring tracer
  "temp", BH6, KZ7 for the slot layout).
- **Biology state and the per-step call on both devices:**
  - BS1-BS14;
  - the run state `pset._kelp.bio` = `BiologyRunState` (defined in gpu/bio/_bio.py; B12a Q5);
  - on the GPU, a `BiologyLaunch` passed as device_step's `bio_hook`;
  - after each step, read the counter with `launch.take_nan_count()`;
  - biology off (bio_hook=None, no biology objects) must stay exactly as today (BS14, G6.10).
- **KelpStatus.DEAD = 5** in the run code (`derive_parcels_state` etc.) and WB1.
- **Plan / ledger:** plan_device_memory(..., biology=True) per IF5 (1), AS1, AS4 (1) notes and BS10:
  - soa_bytes = 67·capacity;
  - static_bytes holds the named biology entries listed in the B12a3 report section;
  - ring_bytes holds temp (and kz later);
  - ledger == plan for a biology run.
- **Output:** BO1-BO8 (Parquet columns and attributes via OUTPUT_BIOLOGY_COLUMNS / OUTPUT_BIOLOGY_ATTRS; float32
  bio_temperature).
- **Checkpoint:** BS12, BS14 (4), IF5 (4) (bio__<column> members; KelpCheckpoint.biology).
- **IF4 / IF5:** _run.py, _io.py and _device.py must match the amended stubs (the binding raises ImportError
  otherwise).

## Files you may write
- src/parcels/kelp/run/_run.py, src/parcels/kelp/io/_io.py, src/parcels/_core/particlefile.py,
  src/parcels/gpu/stream/_stream.py, src/parcels/gpu/device/_device.py;
- thin wiring in src/parcels/gpu/cuda/_devrun.py ONLY if strictly needed (stop and report first if it changes the
  kernel launch);
- interfaces.py only through the `git apply` above.

Do NOT write gpu/bio/*, cuda/bio/*, _kernels.py, tests/, orchestra/. If a numerics change is needed, stop and report
it (the numerics-engineer owns it).

## Tests that must pass (each with --task P6-B12b, ORCHESTRA_LOCK_TIMEOUT=21600, one suite at a time)
- **bio** (`-k`):
  - test_g61_temperature, test_g61_temperature_config, test_g61_no_land_value;
  - test_g62_growth, test_g62_lethal, test_g62_death, test_g62_no_land_value_run;
  - test_g66_config, test_g66_output.
- **biogpu --gpu:**
  - test_g610_biology_off, test_g610_info_normaliser;
  - test_g65_temperature_bitwise, test_g65_growth_lethal_bitwise (except the B4 combined test);
  - test_g65_kernel, except the G4.3 / G6.5 cvt conflict, which is pending a human decision: report its status only.
- **gpu --gpu (full):** the only allowed failure is test_g43_ptx_scan's cvt finding in the bio kernels (same pending
  decision).
- Report every remaining failure with its reason. Allowed reasons: B3 / B4 placeholders, tools/recruitment.py
  (Milestone 2), g66_wc / g67 (later tasks).
- If the first device launch of the biology kernel fails, stop and report: it is the numerics-engineer's code.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature.
- Dependencies: P6-B12a/a2/a3 (2632096d), v1.99, the IF12 archive diff.
- Out of scope: sun table (B3), Kz file / sub-steps (B4), Wc config (task 5), the prototype, recruitment, any change
  to tests or tolerances.

## Rules / report
- One command per Bash call. Edit files with Write / Edit only. Python only via orchestra/bin/run. Never kill a
  process. No `sed -i`, no heredoc scripts.
- A guard refusal means stop and report it to the conductor; never work around it (no other tool, script, heredoc,
  wrapper or agent). D-267 / D-273 M5 exceptions as in _phase6.md.
- D-285: contract mismatches are questions in the report.
- Commit on your branch, without co-author trailers; leave interfaces.py uncommitted.
- Final message (section 8) for orchestra/reports/P6-B12b-integration-engineer.md: the branch and commit, the files,
  tests with results ids, the failures with reasons, the questions.

## Restart note (attempt 2; conductor, 2026-12-26)
- Attempt 1 (worktree agent-acab429b2c2d2a4a8) hit the account's usage limit on 2026-12-18 after the setup steps. It
  wrote no code. Start fresh in your own worktree and leave the old one alone.
- The G4.3 / G6.5 cvt conflict is DECIDED (H1, D-293): P6-T2i changes G4.3 for the biology kernels, in parallel. Your
  branch still has the old test, so test_g43_ptx_scan's cvt finding in the bio kernels stays the one allowed gpu
  failure. Do not touch the test.
- P6-T2i shares the GPU. The locks serialise the suites, so wait for them (ORCHESTRA_LOCK_TIMEOUT=21600).
- The human is committing to main meanwhile. Do not write in the main checkout.
- Commit working steps on your branch as you go, so that another interruption loses little.
