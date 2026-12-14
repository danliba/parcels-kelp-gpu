# P5X-T5c — architect: G2.3d contract questions → DRAFT clarifications CL1-CL5 (pending human)

Cost: 145,426 tokens, 57 tool uses, 522 s.
Result: BLOCKED pending the human. Answers to the test-engineer's three questions are no / no / no.
- MERGE_SPEC v1.81 gained the block "Clarifications CL1-CL5 — DRAFT 2026-12-14, P5X-T5c, pending human" (l. 5106).
  It has DRAFT pointers at WD5, WD7, PX4, TF16, TF28 and TF39, plus a change-log entry (l. 1283).
- No approved text, number, gate, test or YAML changed.

## The five clarifications (recommendation in bold)
- **CL1 (adopt; wording only).** G2.3d must write residual TOML files to test the refusal. Add P5c G2.3d to PX4's list
  and to WD7 (b): its files go only to `load_run_config` / `resolve_run_config`, and no particle moves.
- **CL2 (a).** TF28 asks test_g33_resume (fork vs fork) to write a "residual + parity" file. WD5 / WD7 allow that for
  no one outside PX5 / KX.
  - (a) The other file becomes FILE + FIXW (`w_source = "file"`, `w_file = <any path>`, `w_surface = "fixw"`), written
    by the default helper. No exception is needed. **Recommended.**
  - (b) Name the TF28 case as the one exception; the scan then skips the file.
- **CL3 (adopt).** "Helper" is ambiguous. The scan checks p2lib.py and gpu/_gpulib.py function by function: only the
  parity mapping, `parity_config`, RESIDUAL `record_velocity` and `step_inputs` may write residual.
  - Building a residual step input through a helper, or passing the string "RESIDUAL" to a record builder or loader,
    counts as a residual write.
  - The scan is extended accordingly, with planted cases.
- **CL4 (a).** The _g42lib (records01) and _streamlib (cpu_record_m31, m31_slots) uploads are step inputs, not field
  level.
  - (a) Switch them to FIXW (ii), and add P4.G4.3 launch_shape to TF39. **Recommended.**
  - (b) Keep them residual as an exception. This contradicts WD1 / PX3.
- **CL5 (adopt).** WD7 (d) is extended to allow, by name:
  - the record producers of F-C / F-W / F-B / F-G, unchanged and not re-run (`oracle/p4_cpu_reference.py`,
    `p5_cpu_wrap.py`, `p5_cpu_boundary.py`, `p5_gpu_ref.py`);
  - the five P5X-O1 scripts.

## Consequences for P5X-T7 (from the report, under the recommendations)
- **`ALLOWED` changes.**
  - Remove: `_g42lib.py`, `_streamlib.py`, `oracle/fixture_fixw.py`, the `tests/contract/wfield/` prefix (replaced by
    the named PX4 files) and the `oracle/p5x/` prefix (replaced by the five named files).
  - Keep: the 11 PX5 / KX files; p2lib / _gpulib (under CL3); the PX4 files; G2.3d (CL1); bench/case2.py, soak.py and
    profile_g59.py (WD4); oracle/fixture_kelp_edge.py and p4_cpu_reference.py; the d2 producers.
- **Scan gaps to close.** Add indirect names (`record_velocity`, `step_inputs`, `records01`, `m31_slots`,
  `cpu_record_m31`) and "RESIDUAL" passed to `upload_record` / `cpu_record` / `wsurface` / `load_record`. Files that
  this newly catches:
  - test_g41_bio_hook l. 55-56;
  - test_g43_time_blend l. 169, 184;
  - test_g43_launch_shape;
  - _g45lib l. 63;
  - test_g51_time_interp l. 116-139;
  - test_g22a_step_pins l. 23-25;
  - g21a_thread_child l. 21-23.
- **WD6 (question 3).** The resolver case does not prove that the unknown-key message lists `parity`. Add a case, in
  the same refreeze: `{"mesh_path": MESH, "w_surfce": "fixw"}` raises, and the message names `w_surfce` and `parity`.
  No contract change is needed.

## Out of scope, noticed
- WD4 cites bench/case2.py l. 1150; the TOML write is now at l. 1871 (harmless).
- oracle/p5x/p5x_gpu_ref.py l. 121 and p5x_ck13_driver_fixw.py l. 12 assert `p2lib.PARITY == {continuity, residual}`.
  After the WD5 split, a re-run would fail that assertion (record scripts; noted for the oracle-keeper).
- oracle/p5x/p4_common.py is untracked (the human deletes it).
