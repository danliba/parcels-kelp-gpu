# P5-T4n — test-engineer (sonnet, medium) — move attempt-2 edits to a branch; PW10 fallback-path test (D-211)

**Part 1: move (first, before anything else).** Main's working tree holds P5-T4m2's uncommitted edits to
tests/contract/stream/_bllib.py and test_g42d_builtin_lifetime_gpu.py; the exact diff is
orchestra/archive/P5-T4m2-attempt2.diff (42 lines).
1. `git -C /home/danliba/parcels-gpu worktree add -b p5-t4m3 /home/danliba/bench-runs/t4m3 HEAD`
2. `git -C /home/danliba/bench-runs/t4m3 apply /home/danliba/parcels-gpu/orchestra/archive/P5-T4m2-attempt2.diff`
3. `git -C /home/danliba/bench-runs/t4m3 add tests/contract/stream` then
   `git -C /home/danliba/bench-runs/t4m3 commit -m "P5-T4m2 attempt-2 edits (D-210, D-211), moved off main"` (no trailers).
4. In MAIN, restore the two files to their committed content with the Edit tool (undo exactly the diff's hunks; no git
   checkout / restore). Check: `git -C /home/danliba/parcels-gpu status --short` shows no tests/ change.
**Part 2: PW10 fallback-path test (main checkout).** In tests/contract/kelpstep/test_g23c_release_desync_warning.py add
tests that compare the module's `_warn_outputdt_release_desync` with the file's verbatim copy of the old function (the
reference already in the file), same machinery and comparison as the existing parity tests (warning presence, category,
message, filename / lineno; exceptions type and message; NumPy RuntimeWarnings under catch_warnings + simplefilter
"always"; raise / no raise under np.errstate(all="raise")):
- list inputs: a Python list of floats (on-grid and off-grid), a list with NaN / ±inf, a mixed list of np.float32 and
  float values, an empty list; outputdt {3600.0, 14400.0}, starttime {0.0, 7200.0};
- the overflow case: float64 array np.array([1e308, -1e308]) with starttime -1e308 and 1e308 (|t − starttime| overflows),
  outputdt 3600.0, under the default errstate, errstate(all="raise") and errstate(all="ignore").
Equality to the old function is the assertion, except the reported line of NumPy's OWN RuntimeWarning in the overflow
case, which may differ (same file, same text; D-211 accepted it): compare category, text and filename there, not lineno.
On today's main code (the old function) these tests pass trivially; they guard the PW10 fallback. Then
`orchestra/bin/run python tests/check.py freeze-ids kelpstep`, a run
`ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite kelpstep --task P5-T4n -k g23c` (expect only
the known speed-ratio failure on main), and the same -k run on the PW10 candidate checkout:
`cd`-free: `ORCHESTRA_LOCK_TIMEOUT=21600 /home/danliba/bench-runs/cand-35518f91/orchestra/bin/run python /home/danliba/bench-runs/cand-35518f91/tests/check.py suite kelpstep --task P5-T4n -k g23c`
is NOT possible (its tests are older): instead report the module path the new tests use, so the conductor runs them after
merging. Then `python3 -I orchestra/bin/verify_manifests.py freeze tests` and `... check` -> manifests OK. Do not commit main.
**Files you may write.** the worktree /home/danliba/bench-runs/t4m3 (Part 1 only); in main: the two stream files (restore
only), test_g23c_release_desync_warning.py (additions), expected_ids/kelpstep.json, tests/MANIFEST.sha256.
**Rules.** Write / Edit for files (Part 1's git apply is the only exception); one command per Bash call; Python via
orchestra/bin/run; no probes, no instrumentation; a refused command: stop and report. Never kill.
**Attempt budget.** 3. **Report.** section 8 (branch commit hash, main status after restore, new test ids, -k result,
freeze / check output). Saved as orchestra/reports/P5-T4n-test-engineer.md.
