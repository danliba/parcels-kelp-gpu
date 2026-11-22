# P2-T2 Phase 2 fixtures — oracle-keeper (sonnet, medium, maxTurns 120), main checkout
RERUN (2026-11-22): the first run stopped on the unrecorded R-007 latitude/depth (orchestra/reports/P2-T2-oracle-keeper.md).
Resolved by the human (DECISIONS D-053) and written by P2-T1d (orchestra/reports/P2-T1d-architect.md, read it first):
R-007 point = glamf[:, 256] with the latitude rule in MERGE_SPEC v1.28, 300 m; idx_vel = idx_a, idx_vel_next = idx_b
forward / idx_a backward (KELP); step-fixture mesh setup with set_exact_nearest(mesh, True) and
apply_grid_hash_cell_rule(mesh, "occupancy") as the golden run; F-P start states 24..240 h may come from the p0 golden by
value. Your planned approach from run 1 (tagging cache for idx_vel_next, recorded in `info`) is fine. Standing rule
D-054: a further gap that is a pure clarification following KELP or an existing convention — record it in your report
and in PROVENANCE `info`, and continue (the conductor approves it and has the architect write it into the contract); anything that changes a number, tolerance, gate or expected outcome: stop.
Goal: produce the Phase 2 fixtures of MERGE_SPEC v1.28 (table F-S, F-P, F-E, F-B) under /home/danliba/data/golden/p2/
from UNMODIFIED KELP (orchestra/bin/run-oracle), then freeze the golden manifest. Approval: D-052 (conductor's sanity
check as D-043; no chattr). F-G (golden-content check, audit I2-6) is a test-engineer entry, not a fixture.
Produce exactly the files, variables, shapes, dtypes and self-checks v1.28 specifies:
- p2/kelp_step/static.npz (F-S) and p2/kelp_step/start_h000.npz .. start_h240.npz (F-P: 11 starting states at
  t = 0, 24, ..., 240 h, payload, KELP rk4_step outputs), with the self-check that 12 steps reproduce the p0 golden
  (~/data/golden/p0/kelp/w10_10k/kelp_traj.nc) at t = 14400 s bit for bit, and the wet rows of F-S equal the p1 static
  fixture (~/data/golden/p1/kelp_reader/static.npz).
- p2/kelp_edge/cases.npz (F-E: cases v1.12 S1-S10 built by the design rules in v1.12/v1.28, 3 steps each; S10 uses
  release_step 2 per OPEN-27 (a), D-052); self-check: every row S1-S10 covered, codes as the contract expects.
- p2/kelp_bracket/bracket.npz (F-B: >= 1000 queries, KELP's _resolve_time_bracket + payload).
Every KELP comparison configuration is continuity + residual (KELP has no fixw; MERGE_SPEC v1.5 W8). Time step and
window as the p0 golden (dt 1200 s, W10 records 0-10; D-018, D-002).
Scripts (new, in oracle/; one line each in oracle/README.md): e.g. oracle/fixture_kelp_step.py, fixture_kelp_edge.py,
fixture_kelp_bracket.py; run only via `/home/danliba/parcels-gpu/orchestra/bin/run-oracle python
/home/danliba/parcels-gpu/oracle/<script>.py`. Use KELP's public/internal functions as named in v1.24-v1.28 without
modifying them; where KELP vectorises, do not re-implement — call it.
PROVENANCE.json per folder: inputs with sha256, KELP version and commit, script path, git commit AND sha256 of every
producing script (audit I5-1), env versions, exact commands, created_utc. Commit-state note: scripts are untracked when
you run them; the sha256 is the link (the conductor commits them).
Then: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze golden` and `... check` (tests
scope will show the 3 contract mismatches until the test-engineer re-freezes: expected; any golden mismatch is not).
Guard note: literal absolute paths in every Bash command that writes files (no shell variables, no reliance on cd).
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md v1.12, v1.13, v1.16, v1.24-v1.28 (grep
the headings); tolerances.yaml P2 (per_step, time_bracket, step_mesh, status_mapping notes); orchestra/DECISIONS.md
D-018, D-020, D-021, D-043, D-052; oracle/golden_kelp.py, oracle/golden_provenance.py (reuse helpers),
oracle/fixture_kelp_reader.py; E/kelp/numerics/nemo_cgrid.py :292-500, E/kelp/numerics/integrators.py :6005-6035,
E/kelp/core/particles.py, E/kelp/tracking.py :2690-2760 (E = /home/danliba/parcels-gpu/.pixi/envs/oracle/lib/python3.13/site-packages).
Files you may write: oracle/fixture_kelp_{step,edge,bracket}.py (new), oracle/README.md; /home/danliba/data/golden/p2/**
(new files only); tests/golden/MANIFEST.sha256 (via freeze only).
Tests that must pass: every self-check in v1.28; verify_manifests check with no golden mismatch.
Attempt budget: 3 runs per script. Dependencies: P2-T1c (contract approved, D-052).
Out of scope: tests; fork code; p0/p1 golden (never modify); any contract change — a contract gap or a self-check that
cannot pass as specified: STOP and report (the human must be asked for every contract change, D-048).
Report: final message -> orchestra/reports/P2-T2-oracle-keeper.md (conductor saves): files with sizes and sha256,
self-check results with numbers, script sha256s, anything that contradicts the contract.
