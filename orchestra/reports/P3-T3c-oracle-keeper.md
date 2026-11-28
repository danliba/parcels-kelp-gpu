# P3-T3c F-M rebuild (D-077) and golden freeze — oracle-keeper (sonnet, medium)
Brief: briefs/P3-T3c-oracle-keeper-fm-rebuild-freeze.md · Worktree branch: none (main checkout) · Commits: conductor commit
Cost: 32,440 tokens, 13 tool uses, 449 s.
## Result
PASS. F-M was built into ~/data/golden/p3/kelp_multistep, and all six self-checks pass (as restated by D-077).
The golden manifest is frozen with 74 files, adding p3/kelp_multistep (6) and p3/parcels_schema (2). This was build 1 of 2.
## What changed
oracle/p3_kelp_multistep.py: check-code changes only.
- (3) lon, lat and z must be finite where status != 4, plus a check that non-finite values occur only at status 4.
- (4) the two runs must be bit-identical by bit pattern, NaN included, with equal shape and dtype.
- The script sha256 is 2d525d9d…, recorded in PROVENANCE.
## Tests (self-checks)
(1) 470 ALIVE -> OUTSIDE transitions, on all 5 days.
  - By group: edge_S 157, edge_N 141, edge_W 155, coast 3, surface 14, bottom 0, interior 0.
  - Per day (S/N/W/coast/surface):
    - day 0: 32/27/31/1/2
    - day 1: 33/25/30/0/2
    - day 2: 30/31/33/1/6
    - day 3: 29/32/30/1/2
    - day 4: 33/26/31/0/2
  - 29 particles are OUTSIDE without a prior ALIVE record.
(2) Passes at all 61 times.
(3) Passes.
(4) Passes; KELP runs took 145.3 s and 125.6 s.
(5) Only (1,0), (3,1) and (4,0) occur.
(6) All 200 interior particles stay (1,0).
The (3,2) count is 0. Skipped: (N, 10 m) on days 0 and 1, with 510 elements tested each.
Files (bytes, sha256):
- PROVENANCE.json: 10637, 52d96d7b…
- codes.npz: 3200418, 65832f70…
- kelp_config.yaml: 641, b6ed6aa7…
- kelp_traj.nc: 4053638, 99a7a8c6…
- release_set.npz: 153462, 194df6d1…
- release_set.txt: 104366, f718dfa7…
## Conductor check
- verify_manifests shows no golden mismatch.
- oracle/p3_common.py is unchanged (4274d19d…, as recorded for F-O).
- p3 total is 7.2 MB.
- F-M approved under D-075/D-043 (D-080).
## Attempts
1 of 2.
## Contract issues
none
## Out of scope, noticed
The guard blocked one Bash call that combined a heredoc script edit with an orchestra/bin/lock.py path (an over-block).
Nothing ran in that call.
