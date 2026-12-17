# P6-O2 — oracle-keeper: staging fixtures F-T and F-OFF (CP2 preparation; NOT golden, NOT frozen)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
Build two Phase 6 fixtures against MERGE_SPEC "Contract v1 (Phase 6 rows) — DRAFT r2" (final OK pending, D-272), into a
STAGING folder. Do NOT write ~/data/golden/ or tests/golden/MANIFEST.sha256 and do NOT run any verify_manifests freeze
(the human approves and freezes at CP2). Generator scripts go to oracle/p6/.
- **F-T** `~/data/staging/p6/temperature/` (TS2, VG1): KELP-oracle temperature sampling — KELP's own
  `sample_field_nemo_cgrid` (or the function the contract names) on the October 2013 T file (votemper), through
  orchestra/bin/run-oracle (stock KELP, never the fork), at a designed point set: interior, coast, partial bottom cells,
  edge / halo cells, points exactly on element edges, and a few land / dry ring points (TS4). Store inputs (lon, lat, z,
  record, element if KELP gives it) and KELP's values (float64) as .npz + PROVENANCE (KELP commit, input file sha256).
  Self-checks: values finite where wet; land handling as KELP does it (record it).
- **F-OFF** `~/data/staging/p6/biology_off/` (BS14, VG5a, G6.10): the current build (biology does not exist yet = the
  pre-Phase-6 build), CPU and GPU, on Wc (continuity + fixw): the W10 10k release set plus the F-E coastal / edge starts
  (find them in earlier oracle scripts / golden p2-p5x), 72 steps of 1200 s, outputs every 4 h, a checkpoint at step 36 and
  a resume to step 72, as tolerances.yaml P6 biology_off_identity states. Keep: output files (Parquet), checkpoint
  members, statuses, positions, the device plan bytes and launched kernel names if the run reports them. Run it in a
  DETACHED worktree of main at 09df13ab (`git worktree add --detach ~/bench-runs/p6-o2/wt 09df13ab`), through that
  worktree's orchestra/bin/run. Record the commit. NOTE for the record: VG5a says "at the commit of the human's final
  OK"; the conductor checks at CP2 that src/ has no implementation change between 09df13ab and that commit, else F-OFF
  is rebuilt. GPU parts under the gpu lock (python3 -I orchestra/bin/lock.py gpu -- ...), heavy parts under the machine
  lock (exclusive) — a runloop suite may be running: wait for the lock, do not kill anything.
  Self-checks: statuses ⊂ {1, 3, 4}; resume continuation bitwise equal to the straight run; CPU-run and GPU-run each
  rerun once give bit-identical files (determinism).

## Files to read
orchestra/contracts/MERGE_SPEC.md Phase 6 part only (~l. 5178 to end: TS1-TS6, BS14, VG1, VG5a); tolerances.yaml P6
(temperature_*, biology_off_identity); oracle/README.md; earlier generators for the release sets and run drivers
(oracle/golden_release_set.py, oracle/p5x/*.py, oracle/fixture_kelp_*.py) and orchestra/reports/P5X-O1-oracle-keeper.md
(how fixw runs were driven); orchestra/briefs/_common.md (data paths).

## Files you may write
oracle/p6/ (new scripts), ~/data/staging/p6/temperature/, ~/data/staging/p6/biology_off/, ~/bench-runs/p6-o2/ (worktree,
scratch). Nothing else.

## Tests that must pass
None. Self-checks must PASS; a failing self-check: stop and report.

## Attempt budget
3 runs per part. Python only through orchestra/bin/run or orchestra/bin/run-oracle.

## Dependencies
main 09df13ab.

## Out of scope
F-SUN, F-KZ (P6-O1); golden writes; manifests; freezing; changing any committed oracle script (copy into oracle/p6/).

## Report path
Final message; conductor saves orchestra/reports/P6-O2-oracle-keeper.md. Per fixture: files, sizes, sha256, run time,
peak RSS, each self-check (expected, measured, PASS / FAIL), the point sets and where the contract left them open, the
worktree path and commit; guard-rule exception uses.
