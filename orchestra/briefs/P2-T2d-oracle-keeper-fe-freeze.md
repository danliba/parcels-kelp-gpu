# P2-T2d F-E fixture and p2 golden freeze — oracle-keeper (sonnet, medium, maxTurns 120), main checkout
Goal: write oracle/fixture_kelp_edge.py, build /home/danliba/data/golden/p2/kelp_edge/{cases.npz, PROVENANCE.json} per
MERGE_SPEC v1.28 F-E as amended by P2-T1e (DECISIONS D-057, D-058; orchestra/reports/P2-T1e-architect.md "Inputs changed
for the oracle-keeper"), then freeze the golden manifest for all of p2 (F-S, F-P, F-B already built by the P2-T2 rerun,
orchestra/reports/P2-T2b-oracle-keeper.md; do not rebuild them unless a self-check of theirs fails).
Rules as amended: S5 relative depths in the strongest upward-w columns excluding the artefact cells; open edges without
outflow at a design depth skipped and recorded; S3 from the sweep candidate family that re-finds the natural case of
orchestra/reports/P2-T2c-oracle-keeper.md (do not hard-code its start; assert it is re-found: element (127, 1), k = 4,
(3, 2)); all other rows as v1.28 (S1, S4, S6, S7, S9 incl. the R-007 edge point and its lower node, S10 release_step 2
via KELP build_release_state / activate_released); payload per step and KELP's alpha per step in info. Reuse
oracle/p2_common.py (same mesh setup, payload, step call); the S3 search logic may be adapted from the scratch script
/tmp/claude-1000/-home-danliba-parcels-gpu/55a16c4f-cab6-4c3d-b60a-4a449e768aa2/scratchpad/s3/search.py (copy what you
need into the fixture script; the fixture must not import from the scratchpad).
Self-checks (v1.28 + amendment): every row S1-S10 has >= 1 case; >= 1 S2 per open edge; >= 1 S3 overall (the natural
case); >= 1 S5 case ends at z == 0.0; S7 ring cases unchanged bit for bit; error codes 52 and 61 never occur; no NaN.
PROVENANCE: inputs with sha256, KELP version/commit, script path, git commit, sha256 of fixture_kelp_edge.py and
p2_common.py, env versions, exact command, created_utc, info (skipped edges, S3 margins, alphas, case counts per row).
Then: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze golden` and `... check` (tests scope
will still show contract mismatches until the test-engineer re-freezes: expected; any golden mismatch is not).
Standing rule D-054: a pure clarification (follows KELP or an existing convention, changes no number, tolerance, gate or
expected outcome) — record it in the report and PROVENANCE info and continue; anything else: STOP and report.
Guard note: literal absolute paths in every Bash command that writes files.
Files to read: orchestra/briefs/_common.md; orchestra/reports/P2-T1e-architect.md, P2-T2b-oracle-keeper.md,
P2-T2c-oracle-keeper.md; MERGE_SPEC.md v1.12, v1.16, v1.28 (grep headings); tolerances.yaml P2.G2.2 status_mapping;
oracle/p2_common.py, oracle/fixture_kelp_step.py.
Files you may write: oracle/fixture_kelp_edge.py (new), oracle/README.md; /home/danliba/data/golden/p2/kelp_edge/**
(new); tests/golden/MANIFEST.sha256 (via freeze only).
Tests that must pass: all self-checks; verify_manifests check with no golden mismatch after the freeze.
Attempt budget: 4 runs. Dependencies: P2-T1e. Out of scope: tests, fork code, p0/p1 golden.
Report: final message -> orchestra/reports/P2-T2d-oracle-keeper.md: files with sizes and sha256, case counts per row,
skipped edges, S3 margins, self-check results, script sha256s, golden manifest state.
