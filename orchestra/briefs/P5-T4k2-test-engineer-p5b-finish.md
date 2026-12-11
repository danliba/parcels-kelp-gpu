# P5-T4k2 — test-engineer (sonnet, medium) — finish P5-T4k: runloop proof re-run, freeze, check

**State.** P5-T4k wrote the three P5b files + helpers in the MAIN checkout (uncommitted; see
orchestra/reports/P5-T4k-test-engineer.md). It stopped on a refused command (an unbriefed GPU probe; do NOT retry it in
any form). G2.3c's 32 parity tests passing on today's code are accepted (D-207). The HD4 / BL5 bytes wording goes to
the architect; keep your current assertion.
**Do, in the main checkout, one command per Bash call:**
1. `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite runloop --task P5-T4k -k g31b`
   -> all G3.1b tests fail by the stated mode only (unknown key / refusal wording / absent field); no ImportError,
   fixture or helper error. If a helper defect shows, fix it (Edit), re-run (budget: 5 per signature), report it.
2. If you changed any test or helper in step 1 such that collection changed: `orchestra/bin/run python tests/check.py
   freeze-ids runloop` (else skip).
3. `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `python3 -I orchestra/bin/verify_manifests.py check`
   -> manifests OK expected.
No other runs (no full suites, no GPU runs, no probes, no temporary test files). Do not commit.
**Files you may write.** the P5-T4k test / helper files (fixes only), tests/contract/expected_ids/runloop.json,
tests/MANIFEST.sha256. **Attempt budget.** 5 per signature (task id P5-T4k). **Out of scope.** everything else.
**Rules.** Write / Edit only; Python via orchestra/bin/run; never lock.py; a refused command: stop and report.
**Report.** Final message = section 8 report (failing ids summary + messages, any fixes, freeze / check output).
