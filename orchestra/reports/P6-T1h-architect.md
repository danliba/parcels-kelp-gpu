# P6-T1h architect report — CANCELLED by the human mid-task (D-280); edits not committed
Brief: briefs/P6-T1h-architect-kz-cubic-spline.md · Saved by the conductor (condensed from the agent's final message).

- The agent finished its edits before seeing D-280 / D-281, then stopped without reverting: the reverts belong to
  P6-T1i. Uncommitted diff vs b823e362 is saved at
  /tmp/claude-1000/s/548635848665/scratchpad/P6-T1h.diff (992 lines; 5 files: MERGE_SPEC, gates.yaml, tolerances.yaml,
  bio and cuda.bio stubs).
- Spline text to remove (the agent's list, handed to P6-T1i verbatim in its spawn message):
  - kz_interp setting, KZ10-KZ16;
  - the PI11 / PI12 rows;
  - OPEN-P6-24..26;
  - the kz_spline_host tolerance (rel 1.0e-10, PROPOSED, never approved);
  - the stub constants and fields (KZ_INTERP_*, the 32nd BIOLOGY_KEYS key, the kz_interp / kz_interp_mode fields);
  - the kz_m2 device docstrings;
  - the spline parts of MB4 / MB5 / BS6 / BC1 / BC3 / RW1 / RW2 / RW4 / VG4 / VG5 / the test map / IF2 / IF5 (6).
- To keep (D-281):
  - G6.4b sweep, linear only: test settings S1-S6 (c_curv, c_jump, kz_substep_max) = (1.0, 0.5, 16), (0.25, 0.5, 64),
    (0.1, 0.5, 256), (0.025, 0.5, 256), (0.025, 0.125, 256), (0.01, 0.5, 1024); dt 1200 s; abs / rel null.
  - OPEN-P6-23 closed by D-278.
  - The IR7 Ichthyop setup plan with "linear" (D-280), plus the dispersion-differences note.
  - The restored row label "P6.G6.4 rw_well_mixed_detects_naive", which fixes a P6-T1g defect: v1.97 had joined that
    row to the G6.4b row.
- No approved tolerance number changed. No gate, kind, suite, gpu flag or report path changed. No guard refusal.
- ORCHESTRA.md texts proposed (linear only):
  - "v1.82-v1.96" -> the final version, at l. 269, 284, 359;
  - a new G6.4b row after the G6.4 row;
  - optional: G6.4b in the gate rule, and an IR7 bullet.
- Test note: if the stub fields are reverted, BC1_KEYS stays at 31 keys.

Cost: 70,886 tokens, 148 tool uses, 1,023.7 s (agent usage). Work largely discarded by the D-280 cancellation.
