# P4-T3 Phase 4 harness part: check.py + P4a harness tests (G0.1b, G0.6b, G0.1c) — test-engineer (sonnet, medium)
Brief: briefs/P4-T3-test-engineer-harness.md · main checkout · Commits: none (conductor commits)
Cost: 149,385 tokens, 76 tool uses, 4,487 s.

## Result
PASS. `check.py gates P4a`: G0.1b, G0.6b and G0.1c PASS (canonical evidence harness seq 3). G2.1b, G2.3b, G3.1a and
G3.3a FAIL with missing files, which are P4-T4's. The harness suite passes 71/71 in canonical mode in 199.5 s.
Re-frozen: 100 files.

## What changed (tests/check.py, by item)
- A7-1 (OV1-OV5), entirely in check.py:
  - orchestra_env, lockdir_default, prefix_default, fork_origin (find_spec in a child), self_checks, current_mode and
    mode_line;
  - the first output line says canonical or SCRATCH;
  - results and gates JSON carry orchestra_env, self_checks, mode and mode_reasons;
  - reject_reason refuses records without them, overridden records in canonical mode, and records with other
    overrides in scratch mode.
- CX4: the child env gets ORCHESTRA_GPU_LOCK=held only inside `held("gpu")`; any inherited value is removed.
- A9-2 (host): TreeSampler (summed VmRSS of the pytest tree from /proc every 0.5 s, monotonic) gives
  peak_rss_tree_mb; peak_rss_mb is unchanged.
- OPEN-58 (a): next_seq (flock on $RESULTS/.seq.lock), seq in the JSON and as a 10-digit file-name prefix;
  latest_file orders by (has seq, seq, name).
- TM1: elapsed_s and lock_wait_s use perf_counter; no time.time left.
- Unrequested: collect_ids / freeze-ids sets ORCHESTRA_GPU_LOCK=held for its collect-only child without holding the
  lock. Conductor ruling (D-114 (3)): P4-T4 replaces this with actually taking the gpu lock.

## Tests
- New, in tests/contract/harness/:
  - test_g01b_overrides.py (4)
  - test_g06b_gpu_lock_env.py (3)
  - test_g06b_rss_tree.py (1)
  - test_g01c_evidence_order.py (2)
- expected_ids/harness.json: 71 ids (was 61).
- Stub-failure evidence: all 10 fail against `git show HEAD:tests/check.py` in a scratch clone (output:
  /tmp/claude-1000/-home-danliba-parcels-gpu/9f9d8b57-97f0-48e2-a660-a54678fe6d48/scratchpad/pre_run.txt).
- Harness runs:
  - seq 1: 69/71, the 2 pre-existing defects below;
  - seq 2: 71/71;
  - seq 3: the gates evidence, 71/71, canonical, exit 0.
  - Records: ~/.orchestra-results/harness/000000000{1,2,3}-*.json.
- Frozen-test changes (logged in D-114):
  - TM1 timing: test_g01_timing.py `nested()`, test_g06_locks.py (2 tests) and test_g06a_heavy_lock.py (3 tests)
    move from time.time to perf_counter / monotonic.
  - A7-1: test_g01a_evidence.py good_record() adds orchestra_env and self_checks.
  - Defect: test_g01_timing.py [data]. The nested data run deadlocked on its parent's shared machine lock (data is
    heavy since D-097), so it now gets a scratch ORCHESTRA_LOCKDIR.
  - Defect: test_g06a_heavy_lock.py's static table assertion now matches gates.yaml after D-097 (data, conversion
    and wfield are heavy).

## Attempts
Harness: 1 failing run (signature = the 2 defects), then a pass.

## Contract issues
none, apart from the collect_ids question (ruled by the conductor, D-114 (3)).

## Out of scope, noticed
- `gates P4a` re-ran the heavy kelpstep (~9 min) and runloop (~28 min) suites for missing evidence, under the
  exclusive lock; P4-T2 waited. The agent could not stop the run (kill denied). The first harness run's deadlock held
  the lock for ~12 min.
- The golden scope shows 23 not-in-manifest p4/kelp_rng files (P4-T2 in progress).
