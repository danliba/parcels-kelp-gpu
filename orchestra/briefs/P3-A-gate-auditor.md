# P3-A Phase 3 audit (two sessions: P3-AUD1 items 1-5, P3-AUD2 items 6-10) — gate-auditor

Goal: an independent audit of Phase 3 (ORCHESTRA.md section 8 "Audit report") at the Phase 3 head named in the spawn
prompt. It is written to /home/danliba/parcels-gpu/orchestra/reports/P3-AUDIT.md.
The code and test head is 08e5e565; later commits touch orchestra/ only. Check this with `git diff --stat 08e5e565..HEAD`.
- Verdict (session 2 only): PASS / PASS-WITH-ISSUES / FAIL.
- Each issue is blocker / major / minor, with evidence: a file:line or a results id.
- P3a (G0.1a, G0.6a, G1.1b, G2.1a, G2.2a, G2.3a) is audited with Phase 3.

TURN DISCIPLINE:
- Session 1 writes P3-AUDIT.md in its first 3 turns with the full checklist skeleton, "in progress" per item.
- Every session Writes the whole file again after each item.
- Session 2 reads the file first and keeps items 1-5 as written. It may add a cross-reference but not rewrite them.
- Prefer one read-only script that checks several things.
- Keep the last 4 turns for the item summary (session 1) or the verdict (session 2).

Inputs (only these; no conversation):
- Phase diff: `git diff gate-P2b..HEAD`.
  - code: src/parcels/kelp/io/{_io,interfaces}.py, src/parcels/kelp/run/_run.py,
    src/parcels/_core/{particleset,particlefile}.py, src/parcels/gpu/step/{_cpu,interfaces}.py;
  - oracle: oracle/p3_*.py;
  - tests: tests/check.py, tests/contract/{conftest.py, runloop/, output/, kelpstep/test_g2*a_*, conversion/test_g11b_*,
    harness/test_g0*a_*, expected_ids/}.
- Contract: orchestra/contracts/{MERGE_SPEC.md (v1.32-v1.45), tolerances.yaml, gates.yaml}.
- orchestra/DECISIONS.md D-065..D-094 and OPEN-30..OPEN-48.
- orchestra/RISKS.md (R-009, R-010, R-011).
- Task reports orchestra/reports/P3-*.md, EXCEPT P3-frozen-test-changes.md: do not read it before item 4 is written.
- Results: ~/.orchestra-results/{harness,data,mesh,conversion,wfield,kelpstep,runloop,output}/ and attempts.jsonl. The
  P3-V files are the gate evidence.
- Manifests: tests/MANIFEST.sha256, tests/golden/MANIFEST.sha256, orchestra/bin/INFRA.sha256.
- Fixtures: ~/data/golden/p3/*/PROVENANCE.json.
- KELP source for comparison: the oracle env's kelp package (path in orchestra/briefs/_common.md).

Checklist, session 1 (P3-AUD1):

1. Slots, releases, step grid and run path against the contract:
   - parcels.kelp.run and parcels.kelp.io against v1.33 SL1-SL12 (capacity fixed for the set's life; never a silent drop;
     RETIRED -> FREE; id high-water mark), v1.35 R30 / R31, v1.24 K3-K8;
   - stock path unchanged: check the particleset.py / particlefile.py diff for side effects on it;
   - the design choice in P3-B2a's report ("execute takes start_time from the run clock, stock uses min(t)"): is it
     consistent with the contract, and is it observable to a user?
2. Output:
   - the Parquet writer and metadata against v1.39 O1-O14 and v1.40 SC1-SC7;
   - the fork's stock-path file has the stock keys only;
   - no wall-clock value in the schema (SL10, CK13).
3. Checkpoint and restart against v1.34 CK1-CK13:
   - atomic write; refusals naming their item;
   - no environment read on resume, and capacity from the file;
   - R30 re-check; the record cache rebuilt (CK8);
   - bit-identical continuation across processes (the ck13_driver design: does it really cross a process boundary and
     compare bits?).
4. FROZEN-TEST CHANGES (human request, 2026-11-29). Work this item out independently:
   - Run `git log --format='%h %s' cbda5286..HEAD -- tests/` and `git diff cbda5286 HEAD -- tests/` yourself. cbda5286
     is the P3-T4c freeze.
   - For EVERY change, give: before / after; the reason (DECISIONS entry); and whether it made the check STRICTER,
     EQUIVALENT or LOOSER, judged against the contract rows the test cites (e.g. R30, SL5, SL8, CK11).
   - Consider: what a plausible wrong implementation would now pass that it failed before.
   - State explicitly whether any change loosened a check. A loosening without an approved contract change is at least major.
   - Only after writing this item may you read orchestra/reports/P3-frozen-test-changes.md and note any disagreement.
5. Tests can fail and exercise their claims:
   - stub-failure records (P3-T4a/b/c reports and results);
   - do the tests check what tolerances.yaml P3 / P3a say?
   - any test that would pass with a plausible wrong implementation (e.g. a resume that recomputes capacity, a writer
     that drops RETIRED rows, a checkpoint that is not atomic)?
   - the D-091 AU1 parallel-loop scan and thread-count test.

Checklist, session 2 (P3-AUD2):

6. Manifests and edit history:
   - `python3 -I orchestra/bin/verify_manifests.py check`;
   - every change to orchestra/contracts/ and every re-freeze since gate-P2b traced to an approved decision
     (D-073, D-078, D-079, D-081, D-088, D-090, D-091, D-092 ...);
   - D-054 standing rule: were the conductor-approved clarifications (D-088, D-092 and any other marked "clarification
     (D-054)") pure, or did any change a number, tolerance, gate or expected outcome?
   - no tolerance number or gate changed outside approved decisions (note: the v1.45 thread_count quantity).
7. Gate evidence:
   - can `check.py gates P3` / `gates P3a` pass on stale, partial, dirty or other-data evidence?
   - are the P3-V results at a clean commit with no overrides and all expected ids?
   - the conductor ran `check.py gates P3a` / `gates P3` at the clean 08e5e565 before the audit:
     ~/.orchestra-results/gates-P3a-08e5e56528.json and gates-P3-08e5e56528.json. Check that they rest on the P3-V files.
   - VERIFY harness flake: run 1 (harness/20261129T001534547321Z-08e5e56528-main.json) failed
     test_g01_results_written.py::test_selection_runs_are_not_evidence, with a recorded PYTEST_ADDOPTS `--lf`. Run 2
     passed 61/61. Find the cause. Does an evidence-integrity test that depends on pytest cache state weaken G0.1 /
     G0.1a? Severity?
   - the P3-T2 check.py evidence changes (G0.1a) and the heavy lock (G0.6a, MP1-MP4): do they do what they claim?
8. Fixture provenance and independence:
   - F-O, F-M, F-A (D-076, D-077, D-080, D-082): built by unmodified stock Parcels / KELP in the oracle env, with
     self-checks as claimed;
   - OPEN-47 option (2) (D-078): the analytic check of G3.2b, and what independent (non-KELP) evidence remains (R-001,
     R-010).
9. Memory, risk and long-horizon notes. Memory findings:
   - runloop about 6.4 GB on stubs; kelpstep about 6.9 GB;
   - conversion about 3.5 GB and wfield 4.6-5.0 GB, both above the 1500 MB non-heavy limit (gates.yaml `suites` heavy
     flags);
   - is this a gate-evidence risk (G0.6a)?
   Also: R-009 knife-edge (3, 2) count; R-010 metric factor; R-011; the P3-P1 startup profile (D-083, 173 s per-step
   record blending -> Phase 4). Write notes for Phase 4.
10. Process deviations, judged not fixed:
   - sessions lost to usage limits and the WSL restart, with reports reconstructed by the conductor (P3-T2, P3-T3b,
     P3-T4c);
   - test fixes during BUILD (D-093, D-094; see item 4);
   - P3-B3 not spawned (B2a/B2b covered its targets; output G3.2b files 38/38 on main before VERIFY);
   - stale worktrees removed at the human's request;
   - any Co-Authored-By trailer contrary to CLAUDE.md in commits gate-P2b..HEAD.

Rules:
- Write only orchestra/reports/P3-AUDIT.md, as a whole-file Write each time.
- Bash is read-only otherwise. Running `orchestra/bin/run python tests/check.py suite ...` is allowed (it writes results
  only). runloop is heavy (32 min): prefer existing results.
- Do not commit.

Final message:
- session 1: item summaries and the issues so far;
- session 2: the verdict, and the full issue list with severities.
