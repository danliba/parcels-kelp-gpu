# Parked: P6-T1h cubic-spline Kz interpolation (postponed, not cancelled; D-282)
- P6-T1h-spline-vs-b823e362.diff: the architect's uncommitted P6-T1h edits (MERGE_SPEC, gates.yaml, tolerances.yaml,
  parcels.gpu.bio and parcels.gpu.cuda.bio stubs) as a patch against main b823e362 (MERGE_SPEC v1.97).
  Apply on a branch from b823e362 with `git apply orchestra/parked/P6-T1h-spline-vs-b823e362.diff`.
- The report is orchestra/reports/P6-T1h-architect.md (on this branch and on main).
- Stored as a patch because the conductor may not write orchestra/contracts/ or src/ (guard); applying it is an
  architect / human action when the spline is resumed (real NEMO Kz file in), against the corrected design of D-282.
