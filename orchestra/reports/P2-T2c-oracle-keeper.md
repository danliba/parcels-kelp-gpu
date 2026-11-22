# P2-T2c Search for a natural S3 case — oracle-keeper (sonnet, medium)
Brief: briefs/P2-T2c-oracle-keeper-s3-search.md · Main checkout HEAD fb60a9c9 · Commits: none (scratch only)
Cost: 59,298 tokens, 18 tool uses, 486 s (conductor, from agent usage)
## Result
FOUND — exactly one distinct natural (3, 2) case (W edge) from unmodified KELP (PR #6 e72e3b76, kelp-tracker 1.1.0),
record 0, F-P step call/mesh setup/payload (p2_common). Knife-edge margin (see below). Nothing written under golden/ or oracle/.
## What changed
Scratch only (/tmp/claude-1000/-home-danliba-parcels-gpu/55a16c4f-cab6-4c3d-b60a-4a449e768aa2/scratchpad/s3/):
search.py a8af2c7a8e8ede58d1667d8e2baf4667cfbf8a430beeb451e9c48f1a09814548; result_full.json
9ff75f265f2b6aa9a0e30b423b956d05b24b52bcd0dcc783c2603d5db70507b3 + full.log; look_s3.py
6fed9682161d1ad65622e30d585f98f5c3b1722ea36cc81ce1f6529ce7d210f8. Command: orchestra/bin/run-oracle python
<scratchpad>/s3/search.py --tag full (130 s).
## Method
Outcomes from KELP rk4_step (idx_vel 0, idx_vel_next 1, dt_to_next 86400, dt 1200); stage points by a replica of
nemo3d_step's stage loop with KELP functions only (_make_stage_vels, interp_nemo_cgrid3d, find_containing_elements);
per chunk the replica's "stages ok, end in no element" set == rk4_step's (3, 2) set, end lon/lat bitwise. Bands: wet
elements of each open edge + 2 rows/columns inside (S 1071, N 769, W 1167); 5x5 starts per element at every wet level
mid-depth; corners (10 elements) 21x21, all k; sweep where the first-stage velocity is outward: 0.80..1.20 x
dt·|normal velocity| in 0.01 steps (41), 5 along-edge positions, every k, edge elements.
## Counts
26,056,656 evaluated (8,032,232 unique). Bands: all ALIVE. Corners: S 60,648 / 210 (3,1); N 43,365 / 735; W 77,112 /
1,386; no (3,2). Sweeps: S 4,581,175 ALIVE / 2,961,800 (3,1); N 1,932,700 / 1,278,625; W 6,824,145 / 4,952,075 / 5
(3,2) = one start x5 duplicates. Only codes (1,0), (3,1), (3,2) occur.
## The S3 case
Start lon -101.0408590090663, lat -20.42011585235596, z 5.10017395292553 m (k = 4); element 45979 = (j, i) = (127, 1),
nlev 46, W-edge column (west boundary lon -101.04166412353516; (126..128, 0) dry; no element at i = 0). Result (3, 2),
position reverted, z unchanged; first-stage u -0.06986, v -0.02177 m/s. Stage points all in element 45979: k1 = start;
k2 (-101.04126150723198, -20.42023341729821); k3 (-101.04126156617858, -20.42023345429834); k4 (-101.04166412327912,
-20.42035105606394). End (-101.04166412416888, -20.42035105591615) in no element: 8.9e-10° west of k4 (~9e-5 m); k4
2.6e-10° inside the edge (~3e-5 m), end 6.3e-10° outside (~7e-5 m).
Caveat: knife-edge (~1e-4 m). Conductor note: still 30-70x the P2.G2.1 per_step abs 1e-6 m, so a fork within the CPU
contract tolerance classifies it identically; a GPU build with looser agreement might not (Phase 4 risk).
## Largest "end beyond last stage" margins (all stages inside; end still inside), m
band S 0.0115, N 0.0549, W 0.0362; corner S 0.00086, N 1.661, W 0.631; sweep S 0.0023, N 0.00096, W 0.0010.
## Self-checks
Replica == rk4_step (3,2) set on all starts; the single start re-run alone via p2_common.step gives (3, 2) again.
## Attempts
2 of 3 search runs (smoke --limit 20000, full) + one failed start (import error, fixed); inspect.py renamed (shadowed stdlib).
## Contract issues / proposals
1. ">= 1 S3" met by this case; conductor decides whether a second robust case is needed. 2. Proposed: the F-E generator
re-finds the case by the same procedure (W edge, element (127, 1), k = 4, 0.01 sweep) rather than hard-coding the start.
## Out of scope, noticed
Golden manifest untouched; no freeze.
