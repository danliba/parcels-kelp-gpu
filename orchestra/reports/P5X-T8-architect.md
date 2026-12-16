# P5X-T8 — architect: CL3 scan interpretation for the FIXW helpers (D-264) — report only
Brief: briefs/P5X-T8-architect-cl3-scan-interpretation.md · Cost: 87,353 tokens, 17 tool uses, 111 s · No file edited.

## Verdict: FOLLOWS the approved contract (CL3 + CL4 (a) + WD7); text not silent
- WD7 (MERGE_SPEC l. 5003): flags files that write w_surface "residual" or build a step input with WSurface.RESIDUAL;
  a caller of a FIXW builder does neither.
- CL3 (l. 5150) names the residual helpers as record_velocity, step_inputs (+ parity mapping, parity_config); records01,
  m31_slots, cpu_record_m31 are not named.
- CL4 (a) (l. 5151) makes records01 / cpu_record_m31 / m31_slots FIXW step-input builders of fork-vs-fork tests, class
  (ii); their callers are (ii) under PX3 (l. 5011), TF37 / TF39 / TF42.
- WD7 classes (a)-(d) have no place for those callers; flagging them would fail compliant files.
- Parity helpers are allowed at their definition (p2lib, _gpulib, function level), so they can only be policed at
  callers; _g42lib.py / _streamlib.py are NOT allowed, so a RESIDUAL at the FIXW helpers' definitions fails the scan and
  names the file (stricter). Planted cases l. 418-421 (residual forms caught) and l. 428 (fixw callers not flagged).
- The P5X-T5c "Consequences" list (add records01 etc. as indirect names) predates CL4 (a) and is advice, not contract.

## Limitation (either reading)
A surface held in a variable is not seen (e.g. s = "RESIDUAL"; upload_record(..., s), or a future records01(surface)).
No such helper outside LOADER_NAMES exists today (grep over tests/, bench/, oracle/).

## Options
- (A) Confirm; no text or test change; no gate effect. RECOMMENDED.
- (B) Confirm + CL6 clarification at the next contract edit after the gates (draft wording below); needs a tests-manifest
  refreeze; no test change now (a future surface-taking helper must join LOADER_NAMES).
  > CL6 (WD7, CL3, CL4 (a)). A step-input builder that CL4 (a) switched to FIXW (_g42lib.records01,
  > _streamlib.cpu_record_m31, _streamlib.m31_slots, and their successors) is checked at its definition: its file is not
  > on WD7's allowed list, so a residual write in it (text, mapping, `WSurface.RESIDUAL`, or "RESIDUAL" passed to a
  > record builder or loader) fails the scan, naming the file; a file that only calls such a builder does not build a
  > RESIDUAL step input and is not a residual user. The residual helpers of CL3 (the parity mapping, parity_config,
  > record_velocity, step_inputs, and their successors) are checked at every caller, because their definitions are
  > allowed. A test helper that takes the surface as an argument is a record builder or loader in CL3's sense: passing
  > "RESIDUAL" to it is a residual write.
- (C) Flag the three names at every caller: NOT recommended (contradicts CL4 (a) / PX3 / WD1, needs a new WD7 class,
  weakens the scan, refreeze + G2.3d rerun affecting P5c).
