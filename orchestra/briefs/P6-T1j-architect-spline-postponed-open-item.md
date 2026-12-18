# P6-T1j — architect: the postponed cubic-spline Kz option as an OPEN item in v1.98 (D-282)

Read orchestra/briefs/_phase6.md first.

## Goal
The human corrected D-280: the cubic spline is POSTPONED, not cancelled (D-282). P6-T1i removed the P6-T1h spline text
from the working tree; main stays linear-only. Add, within v1.98 (same change-log entry, amended), ONE open item. Do not
add a setting, a row of the settings table, a tolerance or a stub change.
- A new OPEN-P6 row (next free number; if P6-T1i marked OPEN-P6-24..26 "withdrawn", replace those marks with a pointer
  to the new row): "Kz interpolation `cubic_spline` (postponed until the real NEMO Kz file is in, D-282)". State the
  corrected design of 2026-12-17 verbatim in substance:
  - true natural spline;
  - gradient 0 where Kz is clipped;
  - analytic derivative in metres;
  - linear for columns with fewer than 4 water W-levels;
  - water W-levels only, including the seafloor W point;
  - coefficients on the host per snapshot;
  - linear in time.

  The status is "postponed; decided by the human when the NEMO Kz file is in". Point to the parked work: branch
  p6-spline-parked, orchestra/parked/P6-T1h-spline-vs-b823e362.diff, report orchestra/reports/P6-T1h-architect.md.
  Next to the corrected design, add ONE line (the human's request, 2026-12-17) listing where the parked patch differs
  from it, in substance: "Parked patch differs: natural end conditions and gradient 0 at clipped Kz are not built,
  only open there as OPEN-P6-24 / -25; no linear fallback below 4 water W-levels (it splines from 2 levels up)."
- Add one pointer sentence at KZ5 / OPEN-P6-12: "linear" is the only mode in Phase 6; the spline is the new OPEN row.
- If P6-T1i wrote "cancelled" or "withdrawn" about the spline anywhere (change log, IR7, D-280 note), change it to
  "postponed (D-282)".

## Files you may write
orchestra/contracts/MERGE_SPEC.md; gates.yaml / tolerances.yaml only where P6-T1i's text says "cancelled" about the
spline. The stubs must not change: they stay byte-identical to b823e362.

## Tests / budget / dependencies / out of scope
- Tests: none run.
- Budget: 1 short pass.
- Dependencies: P6-T1i's v1.98 working tree.
- Out of scope: any setting, number or stub; resolving the spline's design.

## Report path
Final message (the conductor saves it as orchestra/reports/P6-T1j-architect.md), with each sentence added or changed
(old -> new).
