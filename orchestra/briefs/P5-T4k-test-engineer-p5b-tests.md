# P5-T4k — test-engineer (sonnet, medium) — the three P5b contract tests (G2.3c, G3.1b, G4.2d), stub-failure proof, freeze

**Goal.** Write the gate group P5b's three test files exactly as gates.yaml P5b and MERGE_SPEC v1.79 specify, prove
each fails on today's code, freeze ids and the tests manifest:
- tests/contract/kelpstep/test_g23c_release_desync_warning.py — v1.79 PW10's test idea and tolerances
  P5b.G2.3c release_desync_warning / release_desync_speed (old function copied verbatim from
  src/parcels/_core/particleset.py `_warn_outputdt_release_desync` as the reference; the input table of PW10 (iv) ×
  outputdt × starttime; catch_warnings / errstate checks; one stock-path execute; speed ratio ≤ 0.1 on 10^6 times,
  so it FAILS on today's code; 6.6 M times reported, not gated).
- tests/contract/runloop/test_g31b_builtin_lifetime.py — BL1-BL4, BL6-BL8, BL10, tolerances P5b.G3.1b lifetime_config,
  retirement_step, cpu_identity, cpu_restart (scenarios BL-A..BL-F on W10 as BL10 defines; reference = the same run
  with the Python lifetime kernel; CK13 restart in a new process).
- tests/contract/stream/test_g42d_builtin_lifetime_gpu.py — BL5, BL6, BL7, BL10, BL11, tolerances P5b.G4.2d
  gpu_identity, cpu_gpu_bookkeeping, sync_points, host_work, gpu_restart; child processes as the stream suite's other
  runs (GS2, CX5; reuse _streamlib.py / _looplib.py helpers).
Expected failure mode on today's code: G3.1b / G4.2d by `lifetime_s` being refused as an unknown key (C2) — the stub
field is NOT in main (D-205: it is committed with the built-in lifetime build), so the tests must not rely on
`KelpRunConfig.lifetime_s` existing at import time (pass the key through the run config TOML / mapping as C2 states);
G2.3c by the speed ratio (≈ 1). Any other failure mode on today's code (ImportError, fixture error) is a test defect.
**Route** (P5-T4f / P5-T4i precedent): write in the MAIN checkout /home/danliba/parcels-gpu (no worktree).
1. Write the three files (Write / Edit only), helpers in the suites' existing _*.py only if needed (say which).
2. `orchestra/bin/run python tests/check.py freeze-ids kelpstep runloop stream`.
3. Stub-failure proof, one command each (iteration runs, -k allowed, not evidence):
   `orchestra/bin/run python tests/check.py suite kelpstep --task P5-T4k -k g23c`,
   `... suite runloop --task P5-T4k -k g31b`, `... suite stream --gpu --task P5-T4k -k g42d`.
   Every new test must FAIL (or error only by the stated mode); record the ids and one-line messages. Do NOT run the
   full suites (a gates-P5 run holds the machine in a fixed checkout; your runs wait behind it).
   Prefix every suite command with the lock wait limit (the guard allows VAR=value before orchestra/bin/run):
   `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite ...`.
4. `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check` -> manifests OK (this also covers the
   P5-T1v contract text committed at 6b9b0836). If the check lists golden lines (P5-O1b3 may run in parallel), report
   them verbatim and do not act.
5. Do not commit (the conductor commits).
**Files to read.** gates.yaml group P5b (end of file); tolerances.yaml P5b block (grep "P5b."); MERGE_SPEC v1.79 rows
BL1-BL11, PW10, the P5b tolerance rows and BUILD placement (grep "^| BL", "^| PW10", "P5b."), v1.25 C2, v1.34 CK13,
v1.47 HD2 / HD4, v1.63 SB3; src/parcels/_core/particleset.py l. 440-540 (read only); the existing tests of the three
suites for fixtures and helpers (e.g. runloop/_rl.py, stream/_streamlib.py, test_g33_continuation.py,
test_g31a_host_bookkeeping.py, kelpstep/test_g23_run_config.py); tests/contract/expected_ids/{kelpstep,runloop,stream}.json.
**Files you may write.** the three new test files; helper modules in those suites' directories (new or extended, listed
in the report); tests/contract/expected_ids/{kelpstep,runloop,stream}.json (via freeze-ids); tests/MANIFEST.sha256 (via freeze).
**Contract sections.** v1.79 BL1-BL11, PW10, P5b tolerance rows, BUILD placement; v1.25 C2; v1.34 CK13; v1.47 HD2 / HD4.
**Tests that must pass.** none new (all three files must FAIL on today's code); existing tests untouched.
**Attempt budget.** 5 failing runs per signature (check.py --task P5-T4k). **Dependencies.** 6b9b0836 (contract), D-202,
D-205. **Out of scope.** src/, contracts, tolerances; changing any existing test. A contract gap: stop and report.
**Rules.** One command per Bash call; Python via orchestra/bin/run; suites take their locks themselves (never lock.py);
a refused command: stop and report, do not rephrase. Never kill anything.
**Report.** Final message = section 8 report (files, failing ids + messages per suite, freeze / check output, any
contract gaps). Saved as orchestra/reports/P5-T4k-test-engineer.md.
