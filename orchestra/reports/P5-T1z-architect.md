# P5-T1z architect (second pass under this id, 2026-12-12): D-219 (1)/(2) and D-224 (2) into the contract

Brief: orchestra/briefs/P5-T1z-architect-d219-d224-text.md. Text only; no number, tolerance, abs, rel, horizon, gate,
kind, suite, gpu flag, test or code changed (conductor check: the contract diff touches no abs / rel / horizon /
exact_expected / kind line; gates.yaml unchanged).

- MERGE_SPEC.md: header paragraph (l. 166-175); change-log entry (l. 1143-1161); v1.48 FK11 (3) dated note on the G4.3
  scan's name resolution (D-219 (1), as in _g43lib.py a19b69e7) and test idea (l. 3074); v1.79 BL10 new item (8)
  warnings: X and Y warning lists equal on CPU and GPU, CK13 X-resumed-vs-X-unbroken exempt (D-219 (2), a19b69e7 /
  d298e052) (l. 4481); v1.79 tolerance table rows cpu_identity, cpu_restart, gpu_identity (horizon now BL-A..BL-F,
  D-224 (2)), gpu_restart (l. 4549-4556).
- tolerances.yaml: header status line; change-log entry (l. 406-417); P4.G4.3 source_scan quantity (l. 1967-1972); P5b
  block comment; P5b.G3.1b cpu_identity / cpu_restart and P5b.G4.2d gpu_identity (scenarios BL-A, BL-B, BL-C, BL-D,
  BL-E and BL-F, warning lists included) / gpu_restart quantities.
- Deliberately unchanged: gates.yaml (no scenario list or warning rule there), CK13 row, gate map row G4.3.
- RISKS.md: the guard refuses architect writes to RISKS.md (conductor's file; the brief was wrong). The architect's
  proposed R-012 replacement and new R-013 rows were applied verbatim by the conductor.
- Notes: the id P5-T1z was also used on 2026-12-11 (D-216); this pass is marked "2026-12-12, P5-T1z" with reasons
  D-219 / D-224. A13 (warning comparison has no liveness check; `_bl.run_problems` compares only when both results
  have a "warnings" key) noted, out of scope.

Cost: 171,700 tokens, 65 tool uses, 383 s (recorded by the conductor).
