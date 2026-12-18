# P6-T1j architect report: the cubic spline postponed, as OPEN-P6-27 (v1.98 amended; D-282)
Brief: briefs/P6-T1j-architect-spline-postponed-open-item.md · Saved by the conductor (condensed).

- "cancelled" was changed to "postponed (D-282)" wherever P6-T1i wrote it about the spline:
  - the part's status sentence and the decision coverage row for D-277 item 1;
  - the v1.94 status paragraph;
  - the v1.98 lead and items 2 and 7;
  - the header change log;
  - the gates.yaml and tolerances.yaml change-log comments (comment lines only).
- NEW OPEN-P6-27 "Kz interpolation `cubic_spline` (postponed until the real NEMO Kz file is in)":
  - status: postponed, decided by the human when the NEMO Kz file is in;
  - the corrected design of 2026-12-17 (1)-(7);
  - the difference line: "Parked patch differs: natural end conditions and gradient 0 at clipped Kz are not built,
    only open there as OPEN-P6-24 / -25; no linear fallback below 4 water W-levels (it splines from 2 levels up).";
  - pointers to the branch p6-spline-parked (9df43fa6), the parked diff and the P6-T1h report.
- KZ5 and OPEN-P6-12 point to it. New decision coverage row D-282. v1.98 item 8.
- Deviation from the brief: the row is numbered 27, not the next free 24, because the parked patch's own items are
  OPEN-P6-24..26 and the difference line names them. Conductor: accepted (it avoids two meanings for 24).
- No setting, settings-table row, tolerance, gate or stub changed. No guard refusal.

Conductor checks:
- src/ unchanged since bf9067b7.
- The gates.yaml / tolerances.yaml diffs are comment lines only.

Cost: 81,506 tokens, 37 tool uses, 176.5 s (agent usage).
