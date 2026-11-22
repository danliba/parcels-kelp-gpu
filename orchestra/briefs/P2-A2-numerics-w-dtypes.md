# P2-A2 Seam-W input dtype refusal (P2a G1.4a, audit I6-2, OPEN-21 (a)) — numerics-engineer (sonnet, high), worktree
Goal: implement MERGE_SPEC v1.5 W9 (refuse) in src/parcels/gpu/_wfield.py so that tests/contract/wfield/test_g14a_dtypes.py
passes and test_g14a_seam_fixw.py stays passing, P1 wfield 29 unchanged: w_from_continuity (flux_u, flux_v, area),
surface_fix (w, d, H), column_depth / interface_depth (zw, e3b), w_at_seam (w_cont, d, H) must be float64 and nlev an
integer dtype, else ValueError naming the argument and containing "float64", before any arithmetic; w_file_up float32 or
float64, widened once (FILE results bit-identical for both); fixw_* oracle functions not covered. Also update the
WSource / WSurface docstrings in _wfield.py (:59, :66) to the production default (continuity + fixw, D-048/D-052).
Iterate: `orchestra/bin/run python tests/check.py suite wfield --task P2-A2 --budget 8`. Literal absolute worktree paths.
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.5 (W8-W11), v1.17 M3; tolerances.yaml P2a.G1.4a;
src/parcels/gpu/interfaces.py, src/parcels/gpu/_wfield.py; tests/contract/wfield/test_g14a_*.py (read only).
Files you may write: src/parcels/gpu/_wfield.py only.
Tests that must pass: wfield all (84 expected ids). Attempt budget: 8. Dependencies: step-3 bundle committed on main.
Parallel with P2-A1. Out of scope: anything else. Contract gap: stop and report (D-054 clarifications: list, continue).
Report: final message (section 8 template; not on disk), with worktree branch and commit hashes.
