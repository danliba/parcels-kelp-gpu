# P6-IF12 architect report: IF4 + IF5 (1)-(4) interface amendments for BUILD tasks 1+2 (draft; D-205 practice)
Brief: briefs/P6-IF12-architect-stub-amendments-b12.md · Saved by the conductor (condensed).
- Written only in the worktree ~/bench-runs/p6-if12/wt (branch p6-if12-stubs). The conductor committed it there as
  186f05ba and archived the diff as orchestra/archive/P6-IF12-stub-b12.diff (389 lines; 4 files).
- **device/interfaces.py:**
  - plan_device_memory gains `biology: bool = False` at the END (device_free and tracers kept);
  - the docstring is in force;
  - BIOLOGY_SLOT_BYTES gains "bio_temperature": 4 (sum 24), with IF4's comment.
- **cuda/interfaces.py:** the device_step docstring is in force (bio_hook may be a BiologyLaunch); signature unchanged.
- **kelp/run/interfaces.py:**
  - KelpStatus.DEAD = 5;
  - KelpRunConfig.biology (BiologySettings | None = None) at the END, imported under TYPE_CHECKING;
  - read_tsw `variable: str`;
  - docstrings in force: resolve_run_config, load_run_config, release_into_soa, derive_parcels_state,
    build_record_velocity, AdvectionRK4_3D_KELP.
- **kelp/io/interfaces.py:** OUTPUT_BIOLOGY_COLUMNS["bio_temperature"] = "float"; IF4 comments; IF5 (4) note.
- By design, `import parcels` raises ImportError with this diff until _run.py / _device.py gain the same names.
- No guard refusal.
## Questions (D-285; to the human)
1. BO2 long_name of bio_temperature is in a comment, but OUTPUT_BIOLOGY_ATTRS["bio_temperature"] has no "long_name";
   the frozen test test_g66_output.py:107 expects it in the written file. Add it to the mapping?
2. (a) Is "kz" in `tracers` refused when biology is False? (b) With biology=True, do soa_bytes / total_bytes include the
   24 B per slot (and the constant-mode kz_nsub static bytes)? IF5 (1) says only "DeviceMemoryPlan unchanged".
3. Old "DRAFT r2, pending the human's final OK" phrases in the device / cuda / io interface comments: update them at
   the next contract edit?
4. The write_checkpoint / read_checkpoint docstrings do not name the bio__ members of BS12, and KelpCheckpoint has no
   biology field. Should they?
5. The marks cite "v1.98 IF4 / IF5 (n)" (the rows sit in the v1.95 section).
Cost: 138,434 tokens, 62 tool uses, 272.8 s (agent usage).
