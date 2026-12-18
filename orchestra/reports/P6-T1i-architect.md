# P6-T1i architect report: cubic_spline removed; G6.4b sweep (linear only); F1/F2 precision; MERGE_SPEC v1.98
Brief: briefs/P6-T1i-architect-cancel-spline-g64b-sweep.md · Saved by the conductor (condensed from the agent's final
message; the full sentence list is in the diff of the commit carrying this report).

- Every P6-T1h addition was removed from the five files:
  - kz_interp, KZ10-KZ16, PI11-PI13, OPEN-P6-24..26, kz_spline_host, IF5 (6);
  - the stub fields, and the spline parts of MB4 / MB5 / BS6 / BC1 / BC3 / RW / KZ / VG4 / VG5 / the test map /
    IF2.
- The bio stubs are back to b823e362 (31 BIOLOGY_KEYS).
- **G6.4b, report-only sweep, linear only (D-278 / D-280):**
  - TEST settings S1-S6 (c_curv, c_jump, kz_substep_max): (1.0, 0.5, 16), (0.25, 0.5, 64), (0.1, 0.5, 256),
    (0.025, 0.5, 256) = the test's, (0.025, 0.125, 256), (0.01, 0.5, 1024);
  - dt 1200 s, abs / rel null, one error value per (setting, profile, column);
  - a driver outside pytest, runnable once the random walk exists.
  - OPEN-P6-23 is closed (D-278). D-280's for-later items are in the v1.94 status paragraph. KZ5: linear is the only
    Phase 6 mode.
- **IR7 (new):** the Ichthyop setup plan:
  - time-scheme check, RK4 main run + one report-only Euler run;
  - mixing off first, then on with linear in the fork;
  - horizontal dispersion off (Peliz later);
  - the structural differences, including D-280's dispersion differences.
- **D-281 F1:** VG5a (b) / BS14 (2) / G6.10 / biology_off_identity:
  - `_w_record_kernel` per segment equal up to one trailing lookahead record (as RT8);
  - the `builds` member is out of the bit-identity;
  - other counts are exact; values, outputs and checkpoints are bitwise.
- **D-281 F2:** the VG5a (c)(4) ring list excludes S7's elements: n_ring = 711 − 3 = **708** (fixture PROVENANCE.json).
  "702" in P6-O4b's report, D-281, STATUS and the brief is a slip (see D-283).
- **Fix:** the tolerance-table row label "P6.G6.4 rw_well_mixed_detects_naive" (a P6-T1g defect) is restored.
- No tolerance number, entry, gate, kind, suite, gpu flag or test id changed. No guard refusal.
- **Left for the conductor / human:** the D-281 re-plan and suite policy conflict with existing wording:
  - VG10 "one task merged before the next", B1..B7;
  - "every P2-P5c gate PASSes at every Phase 6 merge";
  - VG5a / G6.10 "at every BUILD merge";
  - VG7 / VG8 "Exp A/B".

  Is G6.10 "touched" by every task?
- ORCHESTRA.md old -> new texts were given (version range ×3, G6.4b row). The conductor's update script uses its own
  G6.4b row text, which is equivalent.

Conductor checks:
- `git diff b823e362 -- src/` is empty.
- No abs / rel line changed in tolerances.yaml.
- 708 confirmed in PROVENANCE.json (n_dry_ring_elements 708, incl. S7 711).
- YAML parse not run by the conductor (guard; see the P6-T1g log); check.py parses both files in the next suite run.

Cost: 350,730 tokens, 171 tool uses, 756.1 s (agent usage).
