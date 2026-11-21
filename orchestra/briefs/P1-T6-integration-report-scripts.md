# P1-T6 G1.3 and G1.5 report scripts — integration-engineer (sonnet, medium), worktree
Goal: two scripts in tools/ that produce the R-gate evidence exactly as tolerances.yaml P1.G1.3 report_contents and
P1.G1.5 report_contents specify (read both entries in full; every numbered content item must appear):
- tools/report_g13_w.py: a = fork continuity W (parcels.gpu.interfaces.w_from_continuity on parcels.kelp.interfaces
  face_fluxes of face_velocities from the W10 crop, positive down), b = GLORYS vovecrtz (W10 crop grid_W, decoded per
  MERGE_SPEC v1.7, negated), records 0..10 and their mean; contents (1)-(6) incl. maps (PNG) at k in {0,1,2,5,10,20,30},
  per-interface and per-region statistics (top layers, shelf, slope, deep, and the river-mouth proxy labelled exactly
  "river-mouth proxy (coastal, vosaline < 34.0 PSU, record 0)" with its column count), surface residual, column-
  integrated non-divergence of b on the fork's mesh, and the four W7 combinations with one line each.
- tools/report_g15_mercator.py: m1-m4 and the verdict rule (OPEN-9 thresholds), each maximum with (j, i) and lat/lon.
Both: take --out <dir> (refuse to overwrite existing files), write <name>.md + <name>.json (+ PNGs for G1.3) there; use
only the fork via parcels.kelp.interfaces / parcels.gpu.interfaces and the derived data (~/data/derived/p0); never
import kelp; record inputs with sha256 and the fork commit in the JSON. They do not decide anything: no proposal text.
Check them by running into a scratch dir outside the repo (e.g. /tmp/claude-1000/p1t6/), keep the runtime reported. The
data-clerk later runs them with --out /home/danliba/data/derived/p1/reports; the conductor copies the .md into
orchestra/reports/.
Files to read: orchestra/contracts/tolerances.yaml P1.G1.3 and P1.G1.5; MERGE_SPEC v1.5 (W7), v1.7, section 8 (coast
subset), v1.1; src/parcels/kelp/interfaces.py, src/parcels/gpu/interfaces.py (public names only); tools/p0_common.py
(paths).
Files you may write: tools/report_g13_w.py, tools/report_g15_mercator.py (new). Not src/, not tests/, not orchestra/.
Tests that must pass: none gated; both scripts run end to end on the Peru crop; conversion and wfield suites unaffected.
Attempt budget: 5 runs per script. Dependencies: P1-T4 and P1-T5 merged into main.
Out of scope: changing the conversion or W code (report a defect instead); any w_source proposal.
Report path: final message -> orchestra/reports/P1-T6-integration-engineer.md (section 8; not on disk); exact commands
for the data-clerk.
