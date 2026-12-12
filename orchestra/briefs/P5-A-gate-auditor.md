# P5-A Phase 5 audit (two sessions: P5-AUD1 items 1-5, P5-AUD2 items 6-10) — gate-auditor

Goal: an independent audit of Phase 5 (ORCHESTRA.md section 8 "Audit report"), including the P5a and P5b gate sets, at
the Phase 5 code head eebdf70c. Write it to /home/danliba/parcels-gpu/orchestra/reports/P5-AUDIT.md.
- Code and test head for the gates: eebdf70c (gates P4a, P4, P5a, P5, P5b all ran there, 2026-12-12). After it: orchestra/
  commits only. Check with `git diff --stat eebdf70c..HEAD -- src tests bench tools orchestra/contracts orchestra/bin`.
- Verdict (session 2 only): PASS / PASS-WITH-ISSUES / FAIL.
- Each issue: blocker / major / minor, with evidence (file:line or a results id).

TURN DISCIPLINE:
- Session 1 writes P5-AUDIT.md in its first 3 turns with the full checklist skeleton, "in progress" per item.
- Every session Writes the whole file again after each item.
- Session 2 reads the file first and keeps items 1-5 as written (it may add cross-references, not rewrite them).
- Prefer one read-only script that checks several things. Keep the last 4 turns for the item summary (session 1) or
  the verdict (session 2).

Inputs (only these; no conversation):
- Phase diff: `git diff gate-P4..eebdf70c` (code: src/parcels/gpu/**, src/parcels/kelp/**, src/parcels/_core/
  particleset.py, bench/, tools/; tests: tests/check.py, tests/contract/**; oracle: oracle/).
- Contract: orchestra/contracts/{MERGE_SPEC.md, tolerances.yaml, gates.yaml}; `git diff gate-P4..HEAD -- orchestra/contracts`.
- orchestra/DECISIONS.md D-156..D-223 and OPEN-85..OPEN-118. orchestra/RISKS.md.
- Task reports orchestra/reports/P5-*.md (P5-AUDIT.md excepted); orchestra/STATUS.md entries from 2026-12-01 on.
- Results: ~/.orchestra-results/{harness,data,mesh,conversion,wfield,kelpstep,runloop,output,gpu,stream}/ and attempts.jsonl;
  gate files gates-{P4a,P4,P5a,P5,P5b}-eebdf70ced.json. Gate evidence at eebdf70c: kelpstep 0000000339, runloop
  0000000340, stream 0000000341, harness 0000000342 (76/77: test_suite_under_limit_warm[data] fails, known and
  pre-existing per D-221; main before the reader fix fails it too, 0000000316), output 0000000343, gpu 0000000344.
  VERIFY (data, mesh, conversion, wfield) at eebdf70c: P5-V2 (ids in its report when present).
- Perf (report gates G4.2c, G5.2, G5.6, G5.8, G5.9): orchestra/perf/P5-*.md / .json / .png (P5-G4.2c-order.md,
  P5-G5.2-prefetch.*, P5-G5.6-bench-case2.*, P5-G5.8-soak.md, P5-G5.9-profile.*, P5-P2a-pw5-pair.md,
  P5-P3a-bl-identity-soak.md, P5-PW9-soak-host-profile.md, P5-D196-identity-reference.md, P5-P4-final-ladder.md once
  present).
- Manifests: tests/MANIFEST.sha256, tests/golden/MANIFEST.sha256, orchestra/bin/INFRA.sha256.
- Fixtures: ~/data/golden/p5/*/PROVENANCE.json (F-W, F-G, F-B).

Checklist, session 1 (P5-AUD1):

1. Performance changes against PW1-PW10, PW3 (with D-196 coastal identity), PW8, BC13: for each merged change (PW5,
   PW10, built-in lifetime BL1-BL11, the reader fix RL1-RL8 / RT4): its BC13 pair or the stated reason it is not judged
   by BC13 (BL: OPEN-113 (a)), its D-196 identity result, its PW3 gate results; is anything merged that a rule says must
   not be? Is the PW8 cumulative factor (P5-P4) read against the BC8 baseline as fixed by the re-check?
2. Built-in lifetime (BL1-BL11, K5 item (6a), D-199 / G4.4b, BL10): is bitwise identity with the Python Lifetime kernel
   proved by G3.1b (CPU) and G4.2d (GPU) for deletions, step, positions and statuses of every particle and for the output
   files? Output rows at the deletion step. The BL5 note: the O(rows) cache rebuild if ACTIVE slots remain.
3. Reader fix (RL1-RL8, RT4, D-213..D-216, D-220, OPEN-118): thread registry, 120 s join, ensure_reader_threads_stopped,
   closers, refusals, exit handler with os._exit(70), reset wrappers with W1 text. Can a stuck thread be hidden? SK4
   acceptance 5/5 (P5-B4 report) vs the no-fix control 4/5; the open explanation of the SK4 growth (two ~860 MB
   anonymous mappings; tracemalloc soak deferred to Phase 5b, D-223): is it recorded as open, and is SK4 itself sound?
4. FROZEN-TEST CHANGES since the Phase 5 test freeze 9ad64054 (P5-T4a-d). Work this out independently:
   - `git log --format='%h %s' 9ad64054..eebdf70c -- tests/` and `git diff 9ad64054 eebdf70c -- tests/`;
   - for EVERY change: before / after, the reason (DECISIONS entry), and STRICTER / EQUIVALENT / LOOSER against the
     contract rows the test cites; what plausible wrong implementation would now pass that failed before;
   - in particular: D-219 (1) G4.3 scan name resolution (skip only names resolving to an attribute of a module that
     imported fine), D-219 (2) G3.1b warning equality and the CK13 exemptions on CPU (a19b69e7) and GPU (d298e052),
     D-210 / D-211 (G4.2d, G2.3c), D-213..D-216 (G4.2e), SK4 rule D-190, P5-T4e / T4f logged changes;
   - state explicitly whether any change loosened a check. A loosening without an approved contract change is at least major.
5. Tests can fail and exercise their claims: the stub-failure records of the P5 / P5a / P5b tests (P5-T4* reports and
   results); any test that would pass with a plausible wrong implementation (e.g. a built-in lifetime that deletes one
   step late in both runs, a reader thread that is never joined but the registry is cleared, warnings compared after
   filtering both to empty).

Checklist, session 2 (P5-AUD2):

6. Manifests and edit history: `python3 -I orchestra/bin/verify_manifests.py check`; every contract change and
   re-freeze since gate-P4 traced to an approved decision; stubs applied by the architect in merge commits (D-205:
   a99f3811 RL8, eebdf70c lifetime_s) byte-identical to what was tested; no tolerance number or gate changed outside
   approved decisions; golden F-B approval (D-204).
7. Gate evidence: can `check.py gates P5 / P5a / P5b / P4 / P4a` pass on stale, partial, dirty or other-data evidence?
   Are 339-344 at the clean eebdf70c, no overrides, all expected ids? The G0.1[data] failure in 342: is the D-221
   ruling (known pre-existing) consistent with gates.yaml (which gate reads it, and did any gate pass because of it)?
   The G0.1[data] timing investigation (P5-T4q report and the conductor's alternated pairs in STATUS).
8. Report gates G4.2c, G5.2, G5.6, G5.8, G5.9 against tolerances.yaml report_contents and MERGE_SPEC BC1-BC13, BR*,
   SK1-SK8, PW1: completeness, the lock-wait share of soak wall times (D-222, P5-P3a addendum), WY GPU labels (D-172),
   like-for-like caveats.
9. Float64 leaks, GPU-only and long-horizon behaviour after tuning: float32 in the device path; VRAM headroom; the
   SK4 growth; what would only fail on real data, over 100 days or on another GPU. Notes for Phase 5b.
10. Process deviations, judged not fixed: the unlocked pytest by P5-T4q overlapping a kelpstep suite (memory rule);
    agents hitting turn limits (P5-B4d) and reports written by the conductor (P5-T4r); P5-P3c's two probes started
    3 min apart under one exclusive lock; the conductor's T4s decision under D-219; the Q3 option stated wrongly then
    corrected (D-223); orchestra-guard false positives; perf runs whose wall includes lock wait.

Rules:
- Write only orchestra/reports/P5-AUDIT.md, as a whole-file Write each time.
- Bash is read-only otherwise. Do NOT run test suites or benchmarks (the machine is in use for measurements; use
  existing results). verify_manifests.py check is allowed.
- Do not commit.

Final message:
- session 1: item summaries and the issues so far;
- session 2: the verdict, and the full issue list with severities.

Cost is recorded by the conductor from the agent's returned usage, not self-reported.

**Addendum for P5-AUD2 (conductor, 2026-12-12 19:20).** After session 1, D-224 / D-225 (human rulings on A1, A2, A6, A8,
A10; contract text 551730c0; RISKS R-012 / R-013) and P5-T4t (G4.2d BL-C / BL-F, 0e61dbeb) were applied. The phase head
for the gates is now 0e61dbeb (src / bench / tools equal eebdf70c; tests and contract changed). All five gate sets
re-ran there: gates-{P5b,P5a,P5,P4a,P4}-0e61dbebd1.json; evidence kelpstep 0000000352, runloop 0000000353, stream
0000000354 (185/185), harness 0000000355 (76/77, the known G0.1[data]), output 0000000356, gpu 0000000357. VERIFY P5-V2
(data, mesh, conversion, wfield and the G4.2c reversed-order runs, orchestra/perf/P5-G4.2c-order.md) at 0e61dbeb: ids
in orchestra/reports/P5-V2-test-engineer.md. Final ladder: orchestra/perf/P5-P4-final-ladder.md. G0.1[data] pairs:
addendum of orchestra/reports/P5-T4q-test-engineer.md. In session 2, re-check items 1-5 only where D-224 / D-225 /
P5-T4t change a finding (mark the finding "resolved by ..." or "accepted by D-224 (n)" as a cross-reference), and
read `git diff eebdf70c..0e61dbeb` (tests, contract) for item 6.
