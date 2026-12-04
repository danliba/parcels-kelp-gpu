# P5-V1 — perf-runner — SK4 host RSS: rerun test_g54_looped_run alone on a quiet machine (D-186)

**Goal.** Tell noise from growth for the SK4 failure seen in gates P5a's stream run on 425a16e1
(test_g54_looped_run::test_sk4_host_rss..., host RSS drift 108.6 MB > 100 MB limit, R-012; P5-I1b's run had 61.8 MB).
Run g54 once, alone, and record the numbers. Report only: no code, test, tolerance or contract change.

**Where.** Main checkout /home/danliba/parcels-gpu at a948b85a (clean). Commands plain, one per Bash call, nothing
chained, no pipes. Read files with the Read tool, not Bash. Never kill processes. If a command is refused: do not
rephrase or split it; stop and report it.

**Steps.**
1. Quiet check (Bash): `free -m`, `uptime`, `nvidia-smi`. Proceed only if no other benchmark or suite is running
   (the conductor has none running); state the load average.
2. `orchestra/bin/run python tests/check.py suite stream --gpu -k g54 --task P5-V1 --budget 1`
   (takes the locks itself; do not add an outer lock).
3. From the console output and the results file it names (Read tool): pass/fail per test; for SK4 the drift value,
   the limit, and the RSS samples by day as printed; the same for SK7 if printed; results file path; commit/clean.

**Files you may read.** tests/contract/stream/test_g54_looped_run.py, tests/contract/stream/scripts/g54_child.py,
the results JSON. **Files you may write.** Nothing in the repo; your final message is the report.
**Contract sections.** MERGE_SPEC SK4 / SK7, R-012 (100 MB host RSS drift). **Tests.** stream suite, -k g54.
**Attempt budget.** 1 run. **Dependencies.** P5-I1 merged (425a16e1); P5-P0 finished (a948b85a).
**Out of scope.** Analysis of the cause; any other suite; any rerun.
**Report.** Final message = section 8 report; saved by the conductor as orchestra/reports/P5-V1-perf-runner.md.
