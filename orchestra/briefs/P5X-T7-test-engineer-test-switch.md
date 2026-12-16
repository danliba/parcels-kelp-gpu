# P5X-T7 — test-engineer: WD5 helper split and test switch to F-C2 / F-W2 / F-B2 / F-G2; refreeze (D-254, D-260, D-261)

## Goal
Apply v1.81 WD5 and the approved CL1-CL5 (D-261) to the frozen tests, in the main checkout:
1. **WD5 helper split**: p2lib PARITY, gpu/_gpulib gpu_run_env, runloop _rl, _bl.write_cfg into a parity helper
   (writes `parity = true`, continuity + residual) and a default helper (writes continuity + fixw explicitly).
2. **Switch the TF rows** (v1.81 TF1-TF46): class (ii) to fixw via the default helper; class (i) and KX to the parity
   helper with `parity = true`.
3. **Metadata asserts**: test_g32a_schema l. 236, test_g33_checkpoint_file l. 179, test_g33_resume l. 68-75.
4. **Fixtures**: point the tests at F-C2 `~/data/golden/p5x/cpu_ref_fixw/`, F-W2 `.../cpu_wrap_fixw/`,
   F-B2 `.../cpu_boundary_fixw/`, F-G2 `.../gpu_ref_fixw/` per TF9-TF14 / TF27 etc. (TF10: if F-C2 slots equal F-C's
   bitwise, record it; the conductor decides which the test reads — default F-C2.)
5. **CL1-CL5** (MERGE_SPEC v1.81 "Clarifications CL1-CL5", approved D-260), per orchestra/reports/P5X-T5c-architect.md
   "Consequences for P5X-T7":
   - G2.3d's WD7 scan ALLOWED list: remove `_g42lib.py`, `_streamlib.py`, `oracle/fixture_fixw.py`, the
     `tests/contract/wfield/` prefix (replace with the named PX4 files) and the `oracle/p5x/` prefix (replace with the
     five named files); keep the rest as listed there; G2.3d itself allowed (CL1).
   - CL3: scan p2lib.py and gpu/_gpulib.py function by function; add the indirect names (`record_velocity`,
     `step_inputs`, `records01`, `m31_slots`, `cpu_record_m31`) and "RESIDUAL" passed to `upload_record` /
     `cpu_record` / `wsurface` / `load_record`, with planted cases. Switch the files this newly catches (list in the
     T5c report) to FIXW where they are class (ii).
   - CL2 (a): test_g33_resume's role-swap "other file" = FILE + FIXW written by the default helper, passing
     `w_source = "file"`, `w_file = <any path>` as explicit overrides (no second helper; architect note P5X-T5d).
   - CL4 (a): _g42lib (records01) and _streamlib (cpu_record_m31, m31_slots) uploads to FIXW; add P4.G4.3
     launch_shape to TF39's tests.
   - WD6: add the resolver case `{"mesh_path": MESH, "w_surfce": "fixw"}` raises, and the message names `w_surfce`
     and `parity`.
6. **Refreeze** the tests manifest (`python3 -I orchestra/bin/verify_manifests.py freeze tests`) and update
   expected_ids if ids change (check.py freeze-ids). This also clears the current MERGE_SPEC.md mismatch (CL approval).

## Attempt 2 (D-262)
Attempt 1 was cut off by a laptop restart (edits 01:13-01:20, no report). Its edits were stashed by the human
(stash "t7-interrupted"): do NOT apply, pop or read that stash; start from the clean tree at HEAD. The golden data is now
frozen (tests/golden/MANIFEST.sha256 committed) and ~/data/golden/p5x is immutable (chattr +i): read only. Attempt 1's
kelpstep run failed 11 tests in test_g23d_parity_refusal.py on main without P5X-I3 (the expected WD2 refusal cases);
state for each failure whether it is that case.

## Files to read
orchestra/contracts/MERGE_SPEC.md v1.81 (WC, WD1-WD7, PX1-PX5, TF1-TF46, CL1-CL5); orchestra/reports/P5X-T5c-architect.md;
orchestra/reports/P5X-T5d-architect.md; orchestra/reports/P5X-T5-test-engineer.md; orchestra/reports/P5X-O1b-oracle-keeper.md
(fixture paths, file names); orchestra/briefs/P5X-I3-T7-wd2-build-and-test-switch.md; the P5X-I3 change
(`git show e50b654b -- src/parcels/kelp/run/_run.py`, read only; not yet on main).

## Files you may write
tests/contract/**, tests/check.py (only if needed), tests/MANIFEST.sha256, tests/contract/expected_ids/*.

## Tests that must pass
On main (without P5X-I3): every switched test passes or fails only on the WD2 refusal it expects from P5X-I3
(G2.3d refusal cases, which need I3). Run the affected suites: `orchestra/bin/run python tests/check.py suite
kelpstep --task P5X-T7`, `... suite runloop ...`, `... suite output ...`, `... suite stream ...`, `... suite wfield ...`,
and `... suite gpu --gpu --task P5X-T7` (one at a time; GPU under its lock). Report pass / fail counts and every
failure's cause. Expected after the I3 merge (conductor runs it): G2.3d 12/12, kelpstep and runloop all pass.

## Attempt budget
5 per failure signature.

## Dependencies
d533cf89 (CL1-CL5 approved); P5X-O1b fixtures built (golden freeze by the human may still be pending).

## Out of scope
src/ (P5X-I3 owns WD2); contracts; golden data; tolerances (never change one). A test that cannot follow the contract
-> stop and report it as a contract question.

## Report path
Return as final message; conductor saves orchestra/reports/P5X-T7-test-engineer.md.
