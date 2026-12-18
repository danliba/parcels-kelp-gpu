# P6-IF12 — architect: the IF4 + IF5 (1)-(4) interface amendments for BUILD tasks 1+2, as a separate worktree (D-205 practice, D-289)

Read orchestra/briefs/_phase6.md first (incl. the D-285 MISMATCH RULE).

## Goal
MERGE_SPEC v1.98 IF4 and IF5 (1)-(4) are pending amendments. They are applied in the commit that adds their
implementation (D-205): the conductor commits them to main just before merging P6-B12b. P6-B12b applies them
uncommitted in its worktree, so `import parcels` and the tests see them.

Write them NOW, but ONLY in the separate worktree /home/danli/bench-runs/p6-if12/wt (branch p6-if12-stubs, at main
bb856654). Never write the main checkout's interface files: adding a field there before its implementation breaks
`import parcels` (D-205).

Apply exactly what IF4 and IF5 (1)-(4) say. Nothing else.
- **IF5 (1):** src/parcels/gpu/device/interfaces.py: `plan_device_memory(..., biology: bool = False)` keyword at the
  END, with its docstring. DeviceMemoryPlan is unchanged.
- **IF5 (2):** src/parcels/gpu/cuda/interfaces.py: the `device_step` docstring (bio_hook may be a BiologyLaunch).
  Signature unchanged.
- **IF5 (3):** src/parcels/kelp/run/interfaces.py:
  - `KelpStatus.DEAD = 5`;
  - the `derive_parcels_state` docstring pairs;
  - `KelpRunConfig.biology` (BiologySettings or None) at the END;
  - the resolve_run_config / load_run_config docstrings (the [biology] table, WB1, the stock-path BC2 check);
  - the `read_tsw` `variable` annotation widened (TS1);
  - the docstring notes on the record cache, bio_apply / bio_record_exit placement, check_fixed_dt and release_biology;
  - every other IF5 (3) item as written.
- **IF5 (4):** the io constants, as IF5 (4) says.
- **IF4 follow-up (D-273 M2, T1'):**
  - parcels.kelp.io.interfaces `OUTPUT_BIOLOGY_COLUMNS["bio_temperature"] = "float"`, with the exact comment texts IF4
    gives (l. ~268 and the long_name ~l. 279);
  - parcels.gpu.device.interfaces `BIOLOGY_SLOT_BYTES` with "bio_temperature": 4, sum 24, with IF4's comment text;
  - the plan_device_memory docstring line IF4 names.

Mark each change "MERGE_SPEC v1.98 IF4 / IF5 (n), applied for BUILD tasks 1+2 (P6-IF12)". Do not touch any other
interface file or name. Do not touch the bio stubs: they are bound by P6-B12a's modules as they are.

## Files you may write
The four interface files above, inside /home/danli/bench-runs/p6-if12/wt/ only.

## Tests / budget / dependencies / out of scope
- Tests: none run. The conductor extracts the diff, checks it and archives it as
  orchestra/archive/P6-IF12-stub-b12.diff.
- Budget: 1 pass.
- Out of scope: MERGE_SPEC and the other contract files (Q8's OPEN-P6-17 note waits for the next contract edit), bio
  stubs, implementation files.

## Report path
Final message (the conductor saves it as orchestra/reports/P6-IF12-architect.md). It contains:
- each change (file, name, old -> new);
- anything in IF4 / IF5 (1)-(4) you could not apply literally, as a question.
