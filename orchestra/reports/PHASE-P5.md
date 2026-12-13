# Phase 5 — performance, prefetch, soak, built-in lifetime (G5.1-G5.9, P5a, P5b, PW3 sets): PASS-WITH-ISSUES (human, D-228; tagged after D-230)

Date: 2026-12-01 .. 2026-12-12.
Agents: architect, test-engineer, oracle-keeper, numerics-engineer, integration-engineer, perf-runner, data-clerk,
gate-auditor ×2, conductor. Task reports: orchestra/reports/P5-*.md (94 + P5-AUDIT.md).
Cost: about 12.8 M agent tokens by the token figures in the task reports' Cost lines (a plain sum; a report naming a
figure twice counts twice) + audit 473,768 (P5-AUD1 245,460, P5-AUD2 228,308; recorded in STATUS because the audit
file is the auditor's own).
Decision: PASS-WITH-ISSUES, approved by the human (D-228: gate, contract text 551730c0, PW8 miss carried to Phase 5X).
Tagged gate-P5 at the commit carrying this report, after D-230: the gate sets were re-run at ae7d48bf (the A14 test fix,
P5-T4u): P5b, P5a, P5, P4a PASS; P4 FAILED once on G4.5 TM2 (gpu 0000000368: 8 _soa_gather_kernel launches with event
time 0.3-1 % above the host cross-check; known intermittent, 10 of 35 runs); per D-230 one re-run on a quiet machine:
gpu 0000000369 271/271, gates P4 and P5a PASS (gates-P4-ae7d48bfcc.json, gates-P5a-ae7d48bfcc.json, rewritten). TM2 is
Phase 5X item 1 (brief P5X-1). The human does the push.

## Gate table
**Final (tag evidence), ae7d48bf (src = eebdf70c; tests + A14 fix), canonical, clean checkout
/home/danliba/bench-runs/gates-ae7d48bf:** P5b PASS (gates-P5b-ae7d48bfcc.json; 363-365), P5a PASS (gates-P5a-ae7d48bfcc.json,
re-written after the re-run; 363-367, 369), P5 PASS (gates-P5-ae7d48bfcc.json; 365), P4a PASS (gates-P4a-ae7d48bfcc.json;
363, 364, 366), P4 PASS (gates-P4-ae7d48bfcc.json re-written; gpu 369 271/271). First P4 at ae7d48bf: FAIL on G4.5 TM2
(gpu 368, 270/271), logs gates-ae7d48bf-P*.log and gates-ae7d48bf-{gpu,P4,P5a}-rerun.log in /home/danliba/bench-runs.
The table below is the audited run at 0e61dbeb.

Generated: PHASE-P5.generated.md. All five sets computed by `check.py gates` at the clean 0e61dbeb, canonical mode, no
overrides, all expected ids (audit item 7).

| Set | Result | Gate file (~/.orchestra-results/) | Evidence |
|---|---|---|---|
| P5b (G2.3c, G3.1b, G4.2d) | all P PASS | gates-P5b-0e61dbebd1.json | kelpstep 352, runloop 353, stream 354 (185/185) |
| P5a (G0.1d, G2.1c, G3.2d, G3.3b, G4.2b, G4.3a, G4.4a, G4.4b, G4.2e) | all P PASS; G4.2c REPORT | gates-P5a-0e61dbebd1.json | 352-357 |
| P5 (G5.1, G5.3, G5.4, G5.7) | all P PASS; G5.2, G5.6, G5.8, G5.9 REPORT | gates-P5-0e61dbebd1.json | stream 354 |
| P4a | all P PASS | gates-P4a-0e61dbebd1.json | harness 355, kelpstep 352, runloop 353 |
| P4 | all P PASS; G4.6, G4.7 REPORT | gates-P4-0e61dbebd1.json | gpu 357 (271/271) |

harness 355: 76/77; the one failure is test_suite_under_limit_warm[data] (G0.1[data], P0), known and pre-existing
(D-221); no Phase 4/5 gate reads it (audit A15). VERIFY (P5-V2): data 35/35 (358), mesh 13/13 (359), conversion
183/183 (360), wfield 86/86 (361). Output 356, gpu 357 as gate evidence. Manifests OK.

## Report gates (conductor's reading)
- **G4.2c order** (orchestra/perf/P5-G4.2c-order.md): stream reversed 185/185, no difference. gpu reversed 270/271:
  test_g42_prefetch.py::test_rt4_exactly_one_reader_thread_runs_during_a_run fails in reversed order (reader threads max
  2). AC4 ("every test's outcome as in canonical order") NOT met. Audit A14 (major): since D-220 a set's reader thread
  lives until the set is collected; in reversed order the preceding reader-exception test's set is not yet collected.
  **Resolved by P5-T4u (D-226): test isolation, not a src/ bug.** 9/10 targeted and 5/5 full reversed runs reproduced
  it; no reader thread survives an explicit close or deletion of its set; the survivor was the failed set held by the
  test's own pytest.raises ExceptionInfo (reference cycle). Fixed in the test at ae7d48bf (release the set explicitly;
  no assertion changed): 10/10 targeted reversed and 1 full reversed gpu run 271/271 (scratch). Gate sets re-run at
  ae7d48bf.
- **G5.6 case 2** (P5-G5.6-bench-case2.md, P5-P4-final-ladder.md): PW8 cumulative factor vs the BC8 baseline on layout
  (a), month runs, ns_per_particle_step_loop: 100k 276.18 -> 243.24 (1.14x), 1M 253.44 -> 182.51 (1.39x), 2M 251.34 ->
  186.46 (1.35x). The 2-3x target (a goal, not a gate) is missed. Why (PW1's limiting resource, audit A17): after the
  built-in lifetime, the profiled 32-day soak (P5-P3a) is bounded by gpu_launch_wait (317.9 s, 75 % of execute 423.5 s);
  host time 0.184 s/step; the user-kernel round trip that dominated before (1,794.9 s) is 73.5 s. Layout (b) 1M probe
  at the head 265.67 ns released-metric vs 315.24 at P5-P0 (my brief paired the loop figure 228.07 with it: wrong metric,
  audit A17). 1k / 10k before/after (D-195, report only): PRE/HEAD 1.15 / 0.92.
- **G5.8 soak**: the 100-day soak ran at 8afbc759, before PW5, the reader fix, PW10 and the built-in lifetime (A19); the
  head has a 32-day profiled soak (P5-P3a: SK3 / SK4 / SK5 / late all false, peak RSS 6.21 GB), not a 100-day one.
- **G5.2 prefetch**: measured before D-220's reader lifecycle; DW3 margin, wait attribution and DW2 (5) sentence missing
  (A18). Phase 5b.
- **G5.9 profile**: as reported; the post-BL limiting resource above.
- **G4.6 / G4.7**: Phase 4 reports, unchanged.

## What Phase 5 merged
PW5 (c24cfb8c, BC13 1M C/B 0.785), PW10 (f5d23bbf, 1M −5.5 %), reader fix one long-lived reader per set RL1-RL8 / RT4
(a99f3811; SK4 5/5 vs no-fix 4/5), built-in lifetime BL1-BL11 (eebdf70c; bitwise identical to the Python Lifetime kernel
on CPU and on GPU for all six BL10 scenarios: G3.1b 353, G4.2d 354; not judged by BC13, OPEN-113 (a)). Each with D-196
coastal identity IDENTICAL (reader fix covered via the BL candidate, D-224 (4)).

## Audit (P5-AUDIT.md): PASS-WITH-ISSUES, 0 blocker, 2 major, 23 minor
- A14 major: G4.2c reversed-order failure (above). Resolved: test isolation, fixed in the test (ae7d48bf, P5-T4u).
- A8 major: SK4 cannot tell a leak from noise; accepted as known limitation (D-224 (1)); RISKS R-012; Phase 5b check.
- A22: contract text 551730c0 (D-219 (1)/(2), D-224 (2); text only, no number) awaits the human's approval (section 10
  item 1). It includes the CK13 warning exemption that the conductor ordered for GPU (T4s) under D-219.
- Accepted / resolved: A1, A2 (D-224), A6 (P5-T4t), A7 (R-013), A9 (R-012), A10 (551730c0), A15 (D-221), A24 (D-222).
- Open minors: A3 (e628a3cb host-time change inside the BL merge), A4 (BL pair metric), A5 (PW5 table outside G5.6),
  A11 (SK4 passes only under D-190: old rule 112.7 MB), A12 (G4.4b compares a function with itself), A13 (no liveness
  check of warning capture), A16 (gates do not check tests/MANIFEST), A17 (PW8 why: written above), A18, A19, A20 (NumPy
  timedelta DeprecationWarning on the GPU resume path), A21 (T4q unlocked pytest; pair run 4 overlapped), A23 (turn
  limits, conductor-written reports), A25 (G4.2c run late; Q3 option first stated wrongly, D-223).

## Process notes
- G0.1[data]: 3 alternated pairs: the reader fix adds no time; both builds flaky (warm 21.6-122.2 s); environmental.
- Conductor errors this phase, caught and corrected: the Q3 tracemalloc option (D-223), the P5-V2 systemd-run cap, the
  layout (b) metric pairing, briefs naming files the guard keeps from the agent (RISKS.md, orchestra/perf/).
- Guard false positives on read-only commands (python -c, heredocs naming orchestra/bin) — infra item for the human.

## Phase 5b list (decided or proposed)
1. (A14: done in Phase 5, ae7d48bf; no 5b item.)
2. Stronger leak check: MB/day over days 10-32 vs a no-fix control + one 100-day soak at the head with restarts and the
   built-in lifetime; bench/soak.py --tracemalloc and lock-wait field (D-222, D-223, D-224 (1)).
3. R-013 rebuild cost measured; G5.2 DW3 margin at the head; source of the DeprecationWarning; G0.1[data] cause.
4. Tuning PW9, PW6, PW4, PW7 (D-217).
5. Report-only extras, not yet run (D-192 / D-193 / D-195; briefs P5-P0c, P5-P0d; figure P5-P1f after each batch), one
   run at a time, KELP and WY first, stock last: KELP (all cores) (a) 1k, 10k, 100k, 2M (+ D-192 (c) 1M); WY GPU (a) 1k,
   10k, 100k (+ D-192 (b) 1M, (c) 1M); stock Parcels (a) 1k, 10k, 100k, 1M. Our GPU's (a) 1k-2M ladder is done (P5-P4).

## Recommendation
PASS-WITH-ISSUES, tag gate-P5 at the commit carrying this report, on two conditions for the human (A14 no longer needs
a ruling: test isolation per D-226, fixed at ae7d48bf, gate sets re-run there): (1) approve contract text 551730c0
(D-225); (2) accept PW8's missed 2-3x target with the stated reason. The built-in lifetime may be used for production (BL-C / BL-F on GPU now pass, D-224 (2)).
