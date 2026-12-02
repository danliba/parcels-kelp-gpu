# P5-T2 — test-engineer (sonnet, medium) — P4b G1.4b month test (fixw month)

**Status: READY (2026-12-02).** Main checkout /home/danliba/parcels-gpu (not a worktree). Do not commit; the conductor
commits. Runs in parallel with P5-T3 (test-engineer, tests/check.py + tests/contract/harness/) and P5-T1e (architect,
contract fixes): do not touch their files; do NOT freeze any manifest (the conductor schedules one re-freeze after
P5-T1e is committed).

**Goal.** Write tests/contract/wfield/test_g14b_fixw_month.py for gates.yaml P4b G1.4b / tolerances.yaml
P4b.G1.4b fixw_reproduction_month (unchanged since D-042 / D-045): the fork's Fix_W reproduction (same code path as
tests/contract/wfield/test_g14_fixw_day.py, P1.G1.4 fixw_reproduction_day) for every M31 record 0..30 against the
approved golden ~/data/golden/p1/fixw/W_2013-10fc_peru.nc (D-163): wet points k < mbathy_raw only, scale
max(|b|, |W_merc|), abs 0, rel 2**-23, metric max; non-bit-identical count per record and floor values (count of
non-zero, median / max |value|) reported in the results, not gated. Mirror the day test's structure, helpers and
result-record keys; work record by record (do not hold the 3.6 GB golden in memory at once).
Then:
1. Stub proof is not applicable in the usual sense (the fork's Fix_W code is merged since Phase 1); instead show the test
   can fail: run it once against a scratch copy of one record perturbed by one ulp at one wet point (scratch file under
   /home/danliba/oracle-scratch/p5t2/, via a test-only path override if the day test has one; otherwise describe the
   check you did) and record the failure.
2. Run the wfield suite: `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite wfield`
   (heavy; one heavy run at a time). Then `orchestra/bin/run python tests/check.py gates P4b`. G1.4b must PASS (D-027:
   before the Phase 5 test freeze). Report peak RSS and duration (wfield is heavy; peak was 4.7 GB in P3).
**Files to read.** tests/contract/wfield/test_g14_fixw_day.py and its helpers/conftest; tolerances.yaml P1.G1.4
fixw_reproduction_day and P4b.G1.4b; gates.yaml P4b; MERGE_SPEC v1.7 L4 and the fixw listing (~l.1136-1142, the
paragraph ~l.1000-1012); ~/data/golden/p1/fixw/PROVENANCE_month.json; orchestra/reports/P5-O1-oracle-keeper.md.
**Files you may write.** tests/contract/wfield/test_g14b_fixw_month.py (new); scratch under
/home/danliba/oracle-scratch/p5t2/. Not check.py, not other tests, not manifests.
**Contract sections.** v1.7 L4, D-027, D-042, D-045; P4b.G1.4b. **Tests that must pass.** wfield suite incl.
test_g14b_fixw_month.py; `check.py gates P4b` PASS.
**Attempt budget.** 5 failing runs per failure signature. **Dependencies.** 837d0713 (month golden), D-163.
**Out of scope.** Contract or tolerance questions (report them); other suites; freezing.
**Report.** Final message (ORCHESTRA section 8 template): test ids, the can-fail evidence, suite results file, gates P4b
output, peak RSS / duration, per-record max rel error and non-bit-identical counts summary. Hand it back once.
