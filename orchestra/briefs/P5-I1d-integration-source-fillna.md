# P5-I1d — integration-engineer (sonnet, high) — finish P5-I1: carry the source through validate_field_data

**Continuation of P5-I1c** (report orchestra/reports/P5-I1c-integration-engineer.md). All rules of
orchestra/briefs/P5-I1-integration-backend-stream-bench.md and D-180 A hold (Write/Edit only for code; each command
plain, nothing chained, no pipes; Python only via orchestra/bin/run; never kill processes; a refused command: do not
rephrase or split it, stop and report it).

**Where.** Your OWN worktree. First `git merge worktree-agent-a93a2f3e40192dece` (P5-I1c, head 31fecbf6; already
contains P5-I1b and main 8e7f2fef). Then `git merge main` (picks up orchestra-only commits; no src/tests change).

**Why.** P5-I1c's runloop run (results runloop/0000000167-...-31fecbf636-worktree-agent-a93a2f3e40192dece.json):
117/129, the 12 g33b tests still fail ("the checkpoint meta has no key forcing"; signature c25100290f80, now 3 of 5).
Conductor read-only trace (scratch srccheck2.py, logged in STATUS): U, V, W carry encoding["source"] into AND out of
preprocess_sgrid_model_data (P5-I1c's fix works), but fs.U.grid._ds has none. The next step in
StructuredModelData.__init__ (src/parcels/_core/model.py l. 195-198) is `validate_field_data(ds)` = `ds.fillna(0)`
(l. 178-179), which drops every variable's encoding.

**Goal.**
1. src/parcels/_core/model.py: keep each data variable's encoding["source"] through validate_field_data (same pattern
   as P5-I1c's preprocess change: read before, set again after; metadata only, no effect on values; D-185). Do not
   change the fillna itself. Then check XGrid.__init__ (src/parcels/_core/xgrid.py, `ds.set_coords(...)`) keeps it.
2. Confirm in a read-only scratch script under /home/danliba/oracle-scratch/p5i1d/ (via orchestra/bin/run, light) that
   for `F.fieldset_from_files(p2lib.W10)` (tests/contract/runloop/_forcing.py) `fs.U.grid._ds[U|V|W].encoding["source"]`
   are the three file paths. State the output in the report. Commit.
3. Task suites (task id P5-I1; each check.py run its own plain command):
   `orchestra/bin/run python tests/check.py suite runloop --task P5-I1 --budget 5` (full; G3.3b), then
   stream `--gpu -k "g53 or gb8 or g42b"` (task P5-I1), then
   `orchestra/bin/run python -m pytest -q -p no:cacheprovider bench/test_release_case2.py`.
   Do not run kelpstep / output (P5-I1c passed them; gates P5a reruns all suites on the merge commit).
4. If g33b still fails: stop after that run (2 attempts left on c25100290f80), report the failing messages; do not
   edit tests.

**Files you may write.** src/parcels/_core/model.py, src/parcels/_core/xgrid.py (only if step 1 shows it needs it),
src/parcels/kelp/io/_io.py (only if needed); scratch /home/danliba/oracle-scratch/p5i1d/.
**Attempt budget.** 2 failing runs on signature c25100290f80; 3 on any other.
**Report.** Final message = section 8 report: branch, commits, results file per suite, scratch output.
Saved by the conductor as orchestra/reports/P5-I1d-integration-engineer.md. Keep turns low (limit 80): write the
report as soon as the bench run returns.
