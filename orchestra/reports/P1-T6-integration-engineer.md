# P1-T6 G1.3 and G1.5 report scripts — integration-engineer (sonnet, medium)
Brief: briefs/P1-T6-integration-report-scripts.md · Worktree branch: worktree-agent-abf096105024caa74 · Commits: 10bf82b5;
merged 1f5a2653
Cost: 91,566 tokens, 21 tool uses, 296 s (conductor, from agent usage)
## Result
PASS — tools/report_g13_w.py and tools/report_g15_mercator.py run end to end on the Peru crop (G1.3 40 s for 11 records,
G1.5 0.1 s); no proposal text; no defect found in the fork code.
## What changed
tools/report_g13_w.py (--out, --derived, --nrec; refuses overwrite; outputs P1-G1.3-w-comparison.md/.json +
maps-record0, maps-mean, surface-residual, nondivergence PNGs; contents (1)-(6); fork commit and input sha256 in JSON;
proxy tmask read from the mesh file); tools/report_g15_mercator.py (m1-m4, (j, i), lat/lon, verdict).
## Tests
Scratch runs in /tmp/claude-1000/p1t6/{g13_full,g15}. Merge (conductor): conversion 87/87, wfield 29/29 on 1f5a2653;
branch check 2 files, 0 outside; manifests OK.
## Attempts
G1.3 2 of 5 (smoke + full), G1.5 1 of 5.
## Contract issues
none
## Out of scope, noticed (orientation numbers from the scratch run; the evidence is the data-clerk run)
- Wet columns 121,243; wet interfaces 5,455,018; shelf / slope / deep 1,907 / 4,219 / 115,117; proxy 88 of 807 coastal
  wet columns. a vs b: median |a-b| ~8e-11, p95 ~3e-10 m/s, correlation 1.0000 below k = 18; max |a-b| 4.8e-4 m/s
  (record 0), k <= 18, shelf surface layers; rms(b) 1.3e-7 vs rms(a) 1.65e-6 at k = 0.
- Surface residual: 7 columns > 1e-8 on record 0, all at i = 371 next to the rule-4 wall (i = 372, face level 0):
  the conversion zeroes the east-face flux into the wall where GLORYS has a finite flux; expected effect of rule 4.
- W7 (record 0): continuity+residual cell divergence ~1e-18; fixw variants w[0] = 0 and divergence up to 7e-5 m/s;
  file+residual w[0] = file W; all four exactly 0 at k >= nlev.
- G1.5: m1 = 0, m2 = 9.155e-5 (close to 1e-4), m3 = 6.154e-5 at (88, 0), m4 = 3.057e-5 at (87, 1): verdict yes.
- Section (5): with b zero at the floor, column non-divergence = b[0] - a[0] (identity ~1e-18); variant keeping the
  file's value at k = nlev shows the 4.8e-4 m/s maximum.
