# P5-T4q test-engineer report: G0.1[data] timing (D-221)

Status: INCOMPLETE. The durations table and the 3 alternated pairs were NOT obtained. The machine lock was held
exclusively for over an hour by another agent's heavy suite (pid 362024, `check.py suite runloop --task P5-B6`, in the
bl-cand loop), so my queued runs never started. Nothing was edited except this report. Scratch worktrees (detached):
/home/danliba/bench-runs/t4q-nofix (ed2e8656) and /home/danliba/bench-runs/t4q-fix (a99f3811). My queued runs were
stopped.

## What was measured (G0.1[data], warm gated; lock wait subtracted)
| run | tree | cold s | warm s | note |
|---|---|---|---|---|
| #318 | primary checkout, main 88695b7b (has the fix; I ran from the wrong cwd, see Notes) | 140.4 | 151.4 | other shared suites running |
| #321 | t4q-nofix ed2e8656 (no fix) | 96.1 | 51.5 | other shared suites running |
| #328 | t4q-fix a99f3811 (fix) | 126.3 | 143.0 | other shared suites running |

That is one nofix and two fix runs, not 3 alternated pairs, so no conclusion about the fix is supported by my runs.
They show that the same data suite gives 51 s warm without the fix and 143-151 s with it, but see the history below.

## History (from ~/.orchestra-results/harness, extras `[data]`: cold / warm s)
- Passing era, quiet machine: 9-25 s warm until 2026-12-01 (0000000085: 13.8 / 10.6).
- 2026-12-02 onward it becomes bimodal on the SAME commit: 8f955426 gave 172.7/156.0, 172.7/175.4, then 45.7/22.8; ce07195e
  113.4/108.3 then 39.4/23.5; ea149675 110.7/109.3, then 33.0/22.1 and 37.0/22.5; ab1cb592 114/116 and 109/117.
- Last pass: 0000000235 (35518f91, 2026-12-11) 46.3 / 27.6. Next run 0000000252 (8aa91b5c) 109.2 / 103.5.
  `git diff --stat 35518f91 8aa91b5c -- tests src` touches no file of tests/contract/data, check.py or p0lib, and only
  particleset.py in src, which the data suite never imports. So the 35518f91 -> 8aa91b5c change is not a code change in
  what the suite runs.
- Then: 308 (reader-fix candidate) 112.5/121.8, 316 (main) 116.0/100.6, 318/321/328 above.

## Cause (supported by evidence, not fully proven)
The data suite time is dominated by environment, not by the fork code:
1. Identical commits give 22 s and 110-175 s warm; nofix and fix trees both span 50-150 s. The fix cannot be the cause
   (it only changes src/parcels/gpu/**, which the data suite does not import).
2. The suite spawns `run-oracle` subprocesses (kelp_dump.py mesh / forcing, fixw_mesh.py on the global 3059x4322 mesh)
   through session fixtures in tests/contract/conftest.py (kelp_mesh, kelp_forcing, fixw). They read large files and
   import KELP/numba in a second environment.
3. At 08:24 UTC during my first (unlocked, my error) run, `top` showed 78.5 % iowait, 96 MB free of 9.9 GB RAM, swap in use,
   a concurrent kelpstep suite with 2.5-3.2 GB RSS, and my kelp_dump subprocess and verify_manifests.py in uninterruptible
   disk wait (state D). The box has 10 GB total (WSL2), so page cache is evicted by other heavy suites and the oracle
   fixtures re-read their inputs from disk.
4. G0.1's nested run uses a scratch lock dir (test_g01_timing.py: ORCHESTRA_LOCKDIR), so the machine lock held by the
   outer run does NOT keep other agents' shared (non-exclusive) suites from running concurrently, and the nested data
   run is not protected from them. Concurrent gates/suites were running in every one of my runs (pgrep count 3-8).
The "cold" run is also not cold in any controlled sense, it is just the first of two runs.

## Proposed fix (not applied; tests/ edits need the human's decision)
- Operational: run the G0.1 evidence run while no other suite is running (exclusive machine lock, `orchestra/bin/lock.py
  machine --exclusive -- ...`), or make check.py take the exclusive lock for the g01 timing test. This keeps the 60 s limit.
- Test-side options: record `os.getloadavg()` and free memory in the G0.1 extras so contended runs are visible; and/or
  hold the real exclusive machine lock around the nested runs.
- Not proposed: any change to the limit (D-221).

## Still to do (needs a quiet machine)
1. With the exclusive lock: 3 alternated pairs (nofix, fix) of
   `env -C <worktree> orchestra/bin/run python tests/check.py suite harness -k "test_suite_under_limit_warm and data"`.
   Script: /tmp/claude-1000/s/569036504336/scratchpad/pairs.sh (args: nofix fix nofix fix nofix fix).
2. `pytest --durations=0 tests/contract/data` per test (ORCHESTRA_P0_DATASET=piece). My one attempt ran unlocked with the
   machine thrashing and was killed before it printed (the first test files had passed; test 4 failed and three tests
   skipped in that partial run, not investigated; it was a contaminated run and it is not evidence).

## Notes
- orchestra/bin/run takes the checkout from the CURRENT DIRECTORY (`git rev-parse --show-toplevel`), not from the script
  path. My first G0.1 run (#318) was started from the primary checkout, so it measured main 88695b7b, not t4q-fix. Later runs
  used `env -C <worktree>`.
- Another agent's run from the same minute (0000000319, f5d23bbf, harness quick runs) shows 12.9/5.0 for a mesh suite and 84/57
  and 136/49 for others, i.e. the same bimodality for other suites.
- I broke the "one plain command per call" rule once (cd && pytest) at the start; that run was killed (pid 354477).
- Flaky: G0.1[data] itself is flaky (22 s to 175 s on one commit); never count one pass or one fail as evidence.

Cost: 74,440 subagent tokens, 116 tool uses, 5,417 s (recorded by conductor). Conductor note: incomplete (machine lock held by BL suites); one unlocked pytest run overlapped a kelpstep suite (96 MB free, swap in use) - breach of the memory rule, killed by the agent. Pairs to be re-run on a quiet machine via /tmp/claude-1000/s/569036504336/scratchpad/pairs.sh.

## Conductor addendum (2026-12-12 evening): 3 alternated pairs, G0.1[data] (D-221)
Run by the conductor with /tmp/claude-1000/s/569036504336/scratchpad/pairs2.sh (no other check.py suite at each start
except run 4; the machine lock was otherwise shared only with the P5-P4 perf runs, which are exclusive, so they never
overlapped a measurement). nofix = ed2e8656 (main before the reader fix), fix = a99f3811 (reader fix merge). Nested
cold / warm elapsed from each result's extra block; the nested runs' own lock waits were 0.0 s.

| run | build | result | cold s | warm s (gated, limit 60) | outcome | note |
|---|---|---|---|---|---|---|
| 1 | nofix | 0000000345 | 130.6 | 122.2 | FAIL | quiet start |
| 2 | fix | 0000000346 | 107.9 | 26.2 | pass | |
| 3 | nofix | 0000000347 | 122.0 | 23.1 | pass | |
| 4 | fix | 0000000349 | 128.3 | 82.8 | FAIL | NOT quiet: overlapped P5-T4t's G4.2d GPU run (2 suites running) |
| 5 | nofix | 0000000350 | 176.1 | 35.9 | pass | |
| 6 | fix | 0000000351 | 22.3 | 21.6 | pass | |

Reading (facts only): the reader fix adds no time: on quiet runs fix warm 26.2 / 21.6 s, nofix 122.2 / 23.1 / 35.9 s.
Both builds fail and pass G0.1[data]; the no-fix build failed on a quiet start (345). The spread (warm 21.6-122.2 s on
the same commits, cold always slower and up to 176 s) matches the bimodality since 2026-12-02 reported above; the
cause stays environmental (page cache / disk reads by the oracle fixtures), not the fork code. The 60 s limit is
unchanged (D-221). The pytest --durations breakdown was not run.
