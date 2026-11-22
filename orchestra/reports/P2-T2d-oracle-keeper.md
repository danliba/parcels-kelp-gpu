# P2-T2d F-E fixture and p2 golden freeze — oracle-keeper (sonnet, medium)
Brief: briefs/P2-T2d-oracle-keeper-fe-freeze.md · Worktree branch: none (main checkout) · Commits: (conductor, with step 3)
Note: the agent finished as the previous conductor session hit its usage limit; its final message was not captured.
This report was written by the conductor from the artefacts (verification 2026-11-22, new session).
## Result
PASS — F-E built per v1.28 as amended (D-057/D-058/D-059), all self-checks pass, p2 golden frozen, no golden mismatch.
## What changed
- oracle/fixture_kelp_edge.py (new, sha256 cba00d7a96f4...0c53, matches PROVENANCE); oracle/README.md (updated);
  oracle/p2_common.py unchanged since P2-T2 (sha256 e1d5103b9387...258e, matches PROVENANCE).
- ~/data/golden/p2/kelp_edge/cases.npz (161,676 B, sha256 64d0592f40de...815ce081), PROVENANCE.json (46,573 B,
  93d5142722...9588); runtime 34.6 s; KELP e72e3b76 (kelp-tracker 1.1.0).
- tests/golden/MANIFEST.sha256: +17 entries (all of p2: kelp_step 13, kelp_bracket 2, kelp_edge 2); 66 lines.
## Tests (self-checks, from PROVENANCE self_checks; conductor re-read cases.npz)
- 108 cases: S1 3, S2 27, S3 1, S4 28, S5 15, S6 5, S7 5, S8 14, S9 8, S10 2 (every row >= 1).
- S2 per open edge: S 10, N 6, W 11. Skipped: N edge at 10 m (256 elements tested, 0 outflow), no case there.
- S3: the P2-T2c case re-found by the sweep (W, element (127, 1), k 4, f 0.99, a 0.1); margin_k4 2.67e-5 m inside,
  margin_end -6.6e-5 m outside (translated plane; literal-formula values -0.73 m also stored). Sweep: 4.5 M candidates,
  exactly one (3, 2). Replica set equals rk4_step's; batch == alone.
- S5: 15/15 end at z == 0.0 (conductor checked the array); top columns (382-383, 170-172), w0 ~ -7.4e-7 m/s; 18 cells
  excluded around R (incl. artefact (111, 371)).
- S7 ring cases unchanged bitwise; codes 52/61 absent; pairs seen (1,0), (3,1), (3,2), (4,0); no NaN; S10 status
  sequence [4, 4, 4, 1]; S4 twins equal originals.
- verify_manifests check (conductor, this session): no golden mismatch; 23 tests-scope mismatches = P2-T3 test files
  and the uncommitted contract (expected until the P2-T3b freeze).
## Attempts
Not recorded (oracle-keeper does not use check.py).
## Contract issues
Clarifications (recorded in PROVENANCE info["clarifications"]; conductor approved under D-054 as D-061):
1. S3 margins: the contract's plane x = lon·M·cos(lat of the point) uses each point's own latitude on absolute
   longitudes (~0.7 m error at lon -101); computed with the translation (lon - lon_SW); literal values kept.
   Information only, not gated.
2. S4 stored as twin cases of every S2/S3 case (own row, same start).
3. Designed S2/S3/S8 edge element = largest outward normal velocity at the depth (first maximum in KELP order).
4. S8 wall depth = mid-depth of the level with the largest eastward u.
5. S7 inland points keep row S7 whatever their outcome; S1/S9/S10 positions from default_rng(20131001).
## Out of scope, noticed
- Stray untracked scratch file oracle/_search_copy.tmp (10.5 kB, copy of the P2-T2c search); not committed; removal
  is the human's (agents may not rm).
Cost: not returned (agent's final message lost at the usage limit).
