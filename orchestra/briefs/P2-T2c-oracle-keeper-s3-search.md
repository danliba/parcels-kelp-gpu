# P2-T2c Search for a natural S3 case — oracle-keeper (sonnet, medium, maxTurns 80), main checkout, SCRATCH ONLY
Context: orchestra/reports/P2-T2b-oracle-keeper.md item 3. MERGE_SPEC v1.28 F-E: ">= 1 S3 case overall (if KELP produces
no S3 in the candidates, the oracle-keeper reports it and the conductor decides; no case is faked)". Conductor decision:
widen the search once before anything else is considered. S3 = (OUTSIDE 3, OUT_OF_BOUNDS 2): all RK4 stage points inside,
end point in no element (v1.12 S3; KELP nemo_cgrid.py domain_failed). This needs an end point beyond the last stage point,
e.g. where outflow accelerates toward the edge, near corners, or along the coast where the open edge meets land.
Search (unmodified KELP via orchestra/bin/run-oracle, record 0, the same step call, mesh setup and payload as F-P/F-E at
t = 0, using oracle/p2_common.py; one step):
- every wet element of the S, N, W open edges and the two rows/columns inside them, every wet level k (not only 10 and
  300 m), start positions on a fine grid inside each element (e.g. 5 x 5 in the horizontal) and at fractions
  0.8..1.2 x dt·|normal velocity| from the edge in steps of 0.01;
- plus the corner elements (SW, NW, and where open edges meet the coast) with a 2-D grid of starts.
Report counts per outcome, and for every (3, 2) found: position (lon, lat, z), element, edge, k4 stage point vs end point.
If none: say so with the candidate count and the largest "end beyond last stage" margin seen.
Write NOTHING under /home/danliba/data/golden/ and nothing in oracle/: scripts and output go to
/tmp/claude-1000/-home-danliba-parcels-gpu/55a16c4f-cab6-4c3d-b60a-4a449e768aa2/scratchpad/s3/ (literal absolute paths).
Files to read: orchestra/reports/P2-T2b-oracle-keeper.md; oracle/p2_common.py, oracle/fixture_kelp_step.py;
MERGE_SPEC.md v1.12 (S2, S3, S8) and the F-E row of v1.28 (grep "F-E"); E/kelp/numerics/nemo_cgrid.py :401-500.
Files you may write: the scratchpad folder above only. Attempt budget: 3 search runs. Dependencies: P2-T2 rerun.
Out of scope: the F-E fixture itself, S5 / N-edge rules (waiting for the human), freezing.
Report: final message -> orchestra/reports/P2-T2c-oracle-keeper.md (conductor saves): candidates, outcome counts, S3
cases found (or none, with margins), scratch script path and sha256.
