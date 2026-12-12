# P5-AUDIT: Phase 5 audit (gate-auditor)

Sessions: P5-AUD1 (items 1-5), P5-AUD2 (items 6-10). Phase 5 code head: eebdf70c. Repository HEAD at audit start: f3f17662.
Brief: orchestra/briefs/P5-A-gate-auditor.md. Read-only; no suite or benchmark was run by the auditor.

Post-head check: `git diff --stat eebdf70c..HEAD -- src tests bench tools orchestra/contracts orchestra/bin` is empty
(only orchestra/ bookkeeping after eebdf70c).

Session 2 (P5-AUD2): phase head for the gates 0e61dbeb (brief addendum). Repository HEAD at session start 84c4142c.
`git diff --stat 0e61dbeb..HEAD -- src tests bench tools orchestra/contracts orchestra/bin` is empty;
`git diff --stat eebdf70c..0e61dbeb` of the same paths touches only MERGE_SPEC.md, tolerances.yaml, tests/MANIFEST.sha256,
tests/contract/expected_ids/stream.json and test_g42d_builtin_lifetime_gpu.py (src / bench / tools equal eebdf70c).
No suite or benchmark was run in session 2 either; the only executions were `verify_manifests.py check`, read-only
scripts over results / JSON files, and one scratch mutation script outside the repo that imports the frozen helper
tests/contract/runloop/_bl.py (no data, no GPU; item 5 cross-reference).

**Verdict: PASS-WITH-ISSUES** (0 blocker, 2 major, 23 minor; full list below; section "Verdict" at the end).

## Issues (running list)

Rows A1-A13 are session 1's, kept as written; the last column is session 2's cross-reference. A14-A25 are session 2's.

| id | sev | item | summary | evidence | status at 0e61dbeb (P5-AUD2) |
|---|---|---|---|---|---|
| A1 | minor | 1 | BC13 (7) (BC8 ladder months + layout (b) 1M probe "after each accepted change") was not run after PW5 nor after PW10; collapsed into one final re-run (P5-P4) at eebdf70c with no decision recorded. Report-only figures, no gate affected. | MERGE_SPEC.md:3781 BC13 (7); STATUS.md:2486 ("not yet run for PW5"); no ladder section after PW5/PW10 in orchestra/perf/P5-G5.6-bench-case2.md (sections 1-12, re-check, PW10 pair only) | accepted by D-224 (3); the final ladder exists (orchestra/perf/P5-P4-final-ladder.md), see A17 for its content |
| A2 | minor | 1 | The reader fix (a99f3811, RT4 one long-lived reader per set) changes the GPU run path's threading but had no D-196 identity run of its own, although D-212 lists "D-196 identity unchanged (result-neutral)" as acceptance; covered only transitively (bl_identity on e8821c1b, which contains a99f3811 and f5d23bbf; P5a G4.2b / P4 G4.2 at f5d23bbf). Its speed effect was never isolated: PW10's pair (B c24cfb8c, C 35518f91) predates it, the BL pair's B (gates-f5d23bbf) already contains it. | DECISIONS.md:3376-3387 (D-212); /home/danliba/bench-runs/identity_ref/ (no reader-fix candidate dir); orchestra/perf/P5-P3a-bl-identity-soak.md:144-147 | accepted by D-224 (4) |
| A3 | minor | 1 | e628a3cb (P5-B6b, inside the BL merge) is a host-time change of the plain GPU sync used with the lifetime OFF too (_finish_plain_call: id -> row map instead of a scan over all rows; _conversion np.where removed), i.e. PW9-type work (PW9 moved to Phase 5b, D-217) merged under the BL feature. Result-neutral by bl_identity (lifetime off) and G4.2d; the BL BC13 pair (informational) shows no slowdown. | src/parcels/kelp/run/_run.py:1383-1410 (e628a3cb hunk); src/parcels/kelp/_conversion.py:291-292 | open (no ruling) |
| A4 | minor | 1 | The BL BC13 pair uses metric ns_per_particle_step_loop, while the PW5 / PW10 pairs and the BC8 re-check use ns_per_particle_step_released (worker.per_day[0]); not on the same basis (BL 1M 204-210 ns vs PW10 C 227 ns). Informational only (OPEN-113 (a)). | orchestra/perf/P5-P3a-bl-identity-soak.md:147; orchestra/perf/P5-G5.6-bench-case2.md:436 | open; the same mix recurs in P5-P4's layout (b) probe line (A17) |
| A5 | minor | 1 | PW8: the PW5 pair table is not in G5.6's markdown (in P5-P2a-pw5-pair.md and key `pw5_pair` of P5-G5.6-bench-case2.json; the perf-runner had no Edit tool). PW8 says "appended to G5.6". | orchestra/perf/P5-P2a-pw5-pair.md:3-5 | open; the PW8 factor is likewise outside G5.6 (A17) |
| A6 | minor | 2 | G4.2d gpu_identity runs BL-A, B, D, E only; MERGE_SPEC BL10's test column lists BL-A..F "(CPU and GPU)". BL-C (K_T = 1, retired in its release step) and BL-F (the set empties; BL5's GPU-only "empty-set test reads rows - retired-not-yet-removed") are never compared X_gpu vs Y_gpu. The approved tolerance entry names the four, so this is a contract-internal inconsistency, not a loosening; but the one BL5 line that exists only on the GPU plain path (loop stop on an emptied set) has no GPU test. | tests/contract/stream/test_g42d_builtin_lifetime_gpu.py:40; orchestra/contracts/tolerances.yaml:4295-4303; MERGE_SPEC.md:4453 (BL10 test column), 4448 (BL5 empty-set sentence) | resolved by P5-T4t (0e61dbeb, D-224 (2)): ID_SCENARIOS A, B, C, D, E, F1 (test l. 40) plus clock equality and the F1 "no ACTIVE slot, clock 72" assertion (l. 106-112); tolerance text 551730c0; stream 0000000354 gpu_identity[C], [F1] passed |
| A7 | minor | 2 | The P5-B6b caveat (after remove_indices at a retirement, if ACTIVE slots remain, `_row_slots` rebuilds its cache in O(rows) at the execute return) is "noted for the architect / audit" only: not in RISKS.md, no OPEN item. Auditor's reading: it happens once per execute call at HD2 (vi), inside SB1 exception (i), so not a contract breach; but G4.2d host_work cannot see it (its 10 active particles all retire, so `_finish_plain_call` returns early) and every production day (daily cohorts, 100-day lifetime) takes this path. | orchestra/reports/P5-B6-integration-engineer.md:25-27; MERGE_SPEC.md:3436 (SB1 (i)); src/parcels/kelp/run/_run.py:1393-1410 | recorded as RISKS R-013 (D-224 (6), D-225); behaviour unchanged, still unmeasured over long horizons (A19) |
| A8 | major | 3 | SK4 (P5.G5.4 host_rss_drift, D-190 rule) does not discriminate: unchanged code fails it (no-fix control 0000000299: 121.4 MB > 100 MB; pre-B4 main 108.6 MB on 2026-12-04; control ctl2 ~+95 MB), the growth is bimodal (slow 0.1-0.7, fast 2.9-4.8 MB/day) in both arms, and its cause (pages of two ~860 MB anonymous mappings becoming resident, owner unidentified) is open; the tracemalloc soak is deferred to Phase 5b (D-223). The reader-fix acceptance "5/5 vs control 4/5" therefore shows the fix adds no growth, not that SK4 measures leaks; G5.4's PASS at eebdf70c (stream 0000000341: max 24.5 MB, slope 0.57 MB/day) is one draw. Disclosed (D-219 (4), D-223), not hidden; but a real leak below ~100 MB / 22 days, and the long-horizon (100-day) behaviour of the 860 MB mappings, are not covered by any gate. | DECISIONS.md:3442-3449 (D-219 (4)), 3471-3476 (D-223); STATUS.md 2026-12-11 23:00, 23:10, 2026-12-12 00:20, 04:20; orchestra/reports/P5-B4-integration-engineer.md:61-67; ~/.orchestra-results/stream/0000000341 (record_property l. 2165-2206) | accepted by D-224 (1) as a known limitation (RISKS R-012 rewritten; Phase 5b: MB/day growth vs a no-fix control + one 100-day soak). Severity kept major (accepted, not fixed). At 0e61dbeb: stream 0000000354 SK4 max drift 29.3 MB, slope 0.82 MB/day: another draw |
| A9 | minor | 3 | The SK4 open item is recorded only in DECISIONS (D-219 (4), D-223) and STATUS; RISKS.md R-012 (G5.4 headroom thin) still reads as of 2026-12-03 and carries none of the Dec 11-12 findings (control failures, bimodal growth, the 860 MB mappings), and there is no OPEN item for it. | orchestra/RISKS.md:16 (R-012) | resolved by R-012 rewrite (D-224 (6), D-225; orchestra/RISKS.md R-012) |
| A10 | minor | 4 | D-219 (1) (G4.3 scan name resolution) and D-219 (2) (G3.1b warning equality) are human decisions applied to frozen tests but are not written into the contract (`grep D-219` in MERGE_SPEC.md / tolerances.yaml / gates.yaml: 0 hits). The warning equality is a requirement beyond BL10 (1)-(7) and the CK13 exemption of it (CPU a19b69e7 by P5-T4p, GPU d298e052 by the conductor's T4s ruling) rests on no contract text. Not a loosening against the contract (see item 4), but the gate tests now hold rules the contract does not. | tests/contract/runloop/_bl.py:388-395; test_g31b_builtin_lifetime.py:387; test_g42d_builtin_lifetime_gpu.py:193; DECISIONS.md:3442-3449 | resolved by 551730c0 (P5-T1z, D-224 (5), D-225): FK11 (3) note, BL10 (8) incl. the CK13 exemption, tolerance quantity texts; no number changed (item 6). The text is "presented to the human with the phase gate" (D-225): formal approval pending (A22) |
| A11 | minor | 4 | The SK4 change (D-190) is a real loosening of the frozen check (growth during days 3-10 no longer counts; a 100 MB ramp over days 3-10 passes by design, test_g54 planted case "ramp"), approved by the human as a contract change (OPEN-109 (e); tolerances P5.G5.4 text, abs unchanged). Recorded here because the phase head passes G5.4 only under the new rule: at eebdf70c the old figure, still recorded, is max_rss_drift_bytes = 109,887,488 > 100,000,000 (stream 0000000341 l. 2205). | DECISIONS.md:3144-3153; tests/contract/stream/test_g54_looped_run.py (diff 2f66d419); stream/0000000341 | unchanged; at 0e61dbeb the old-rule figure is 112,680,960 B > 100 MB (stream 0000000354, sk4 record_property `max_rss_drift_bytes`) |
| A12 | minor | 5 | P5a G4.4b (PW5 table_identity) compares a device function with itself: the table builders `_pw5_node_kernel` / `_pw5_elem_kernel` and the oracle `_pw5_check_kernel` all call the same `_node_sc` / `_elem_geom` (src/parcels/gpu/cuda/_nemo.py:298, 729, 852-878), and the oracle `pw5_table_mismatches` is library code written with the change (src/parcels/gpu/cuda/_probes.py:134-169). A table built from a wrong E passes G4.4b; it can fail only if the two kernels compile the same function differently. As named in the approved contract (D-201 / D-202), so not a loosening; PW5's real neutrality evidence is G4.2b (bitwise vs F-G) and the D-196 identity, both passed. | tests/contract/gpu/test_pw5_tables.py:17-22; MERGE_SPEC.md:3962 (PW5 note) | open (no ruling); G4.2b passed again at 0e61dbeb (stream 0000000354) |
| A13 | minor | 5 | The warning equality (D-219 (2)) has no liveness assertion: no test checks that the real reference run records the stock ParticleSetWarning that made 14 G3.1b tests fail before T4p. Planted cases prove unequal lists are reported (incl. one side empty), but a capture that records nothing on both sides would pass silently. Low risk today (catch_warnings(record=True) + simplefilter("always"), _bl.py run_plan; the 14 CPU and 2 GPU failures before T4p / T4s show the capture is live at eebdf70c's parent). | tests/contract/runloop/_bl.py:252-276 (run_plan), test_g31b_builtin_lifetime.py:223-235 | open (no ruling) |
| A14 | major | 7, 8 | Report gate G4.2c: AC4 ("every test must pass as in canonical order") is not met at the head. test_g42_prefetch.py::test_rt4_exactly_one_reader_thread_runs_during_a_run fails in reversed order (max 2 reader threads). Auditor's reading (not run): since D-220 (a99f3811) `end_execute` is a no-op and a set's reader lives until the set is finalized; in reversed order the test just before the sampled default run is test_rt4_a_reader_exception..., whose set raised inside execute and is still uncollected; before a99f3811 the `finally: gpu.end_execute()` stopped that reader. Behaviour is within RT4 ("one host thread per set") and RL6 ("a thread left waiting by an execute call that raised"); the frozen P4 test counts process-wide threads. So a test-isolation defect exposed by the reader fix, very likely deterministic; but one reversed run only, cause not verified, no ruling yet. | scratch gpu results /home/danliba/bench-runs/scratch-results-g42c/gpu/0000000001-20261212T192801306400Z-0e61dbebd1-HEAD.json (270/271, index 139; previous: test_rr1, test_rt4_a_reader_exception, test_rt5, test_rt4_pinned); tests/contract/gpu/test_g42_prefetch.py:30-36, 104-109, 123-131; src/parcels/gpu/device/_device.py:754-777; src/parcels/kelp/run/_run.py:1441-1445; MERGE_SPEC.md:4024 (AC4); tolerances.yaml P5a.G4.2c | new; needs a human ruling (accept as a test defect + Phase 5b test fix, or require a fix) |
| A15 | minor | 7 | P0 gate G0.1 (gates.yaml P0 G0.1 selects test_g01_timing.py) fails at the phase head (harness 0000000355, and 0000000342 at eebdf70c): G0.1[data] warm 60 s limit. No gate of P4a / P4 / P5a / P5 / P5b selects that file, so none passed because of it; D-221's ruling is consistent with gates.yaml. But G0.1[data] has been bimodal since 2026-12-02 (22-175 s warm on one commit), fails on a quiet start too (0000000345 nofix 122.2 s), the cause (environmental: page cache / oracle fixture reads) is supported but not proven (no --durations breakdown), and a Phase 0 gate is not reproducible at the phase head. | ~/.orchestra-results/harness/0000000355 (only non-pass test_suite_under_limit_warm[data]); orchestra/reports/P5-T4q-test-engineer.md (history; conductor addendum, 0000000345-0000000351); DECISIONS.md D-221 | accepted by D-221 (pre-existing); open for Phase 5b |
| A16 | minor | 7 | `check.py gates` never checks tests/MANIFEST.sha256: evidence is matched on commit, branch, tree fingerprint, config files and the derived / golden manifest FILE hashes only. A committed but un-refrozen contract edit (tests read tolerances.yaml at run time) would not stop a gate from passing; the guard and the manual `verify_manifests.py check` are the only barriers. No effect at the head: manifests OK at 0e61dbeb (no tests / contract change after it). | tests/check.py:142-154, 502-545, 635-704 | new; design note for Phase 5b |
| A17 | minor | 1, 8 | PW8 at the final ladder: the cumulative factor vs BC8 (1.14 / 1.39 / 1.35 at 100k / 1M / 2M, same metric ns_per_particle_step_loop as G5.6 section 4: basis correct) misses the 2-3x target, and PW8 requires the final G5.6 to state "if the target is missed, why (PW1's limiting resource)": stated nowhere (P5-P4 makes no judgement by brief; G5.6 last changed 2026-12-11; STATUS only "target missed"). The factor is in a separate file, not in G5.6 (as A5). The layout (b) 1M probe line compares 228.07 (loop metric) with 315.24 (released metric); the same-basis head figure is 265.67 (ratio 1.19, not 1.38); STATUS 18:10 notes it, the report is not corrected. | MERGE_SPEC.md:3995 (PW8); orchestra/perf/P5-P4-final-ladder.md (HEAD vs BC8; "(b) 1M probe" line); orchestra/perf/P5-G5.6-bench-case2.md:55-83; /home/danliba/bench-runs/case2/json-final/case2_gpu_b_1000000_probe_final.json (worker.per_day[0].ns_per_particle_step_released 265.67, worker.ns_per_particle_step_loop 228.07) | new |
| A18 | minor | 8 | G5.2 is incomplete against its quantity / DW2 (5): the DW3 margin per load is not recorded (the "margin < 2 is a finding" check cannot be evaluated), the post-setup waits (steps 1 / 84 / 156, 8-17 ms) are not tied to a record or cause, and the DW2 (5) sentence ("never waits on disk" or the list of waits) is left to the conductor / human and not written anywhere found. Measured at 4e8eb57e, before the reader-thread lifecycle change (D-220); the head's prefetch is seen only in P5-P4's month JSONs (late_count 0, missing 0, pinned, ring depth 4 at 1M / 2M) and the bl32 soak (late 0). Test idea (ii) was done later (coldpair_identity.json "identical", P5-D196-identity-reference.md), not linked from G5.2. | orchestra/perf/P5-G5.2-prefetch.md:88-114; STATUS.md 2026-12-05 "DW3 margin not recorded (gap)"; /home/danliba/bench-runs/case2/json-final/case2_gpu_a_{1000000,2000000}_final.json worker.prefetch; /home/danliba/bench-runs/identity_ref/coldpair_identity.json | new |
| A19 | minor | 8, 9 | G5.8's 100-day soak ran at 8afbc759 (src = 4e8eb57e: `git diff 8afbc759 4e8eb57e -- src` empty), before PW5, the reader fix, PW10 and the built-in lifetime. No 100-day run of the head exists; the longest is bl32 (32 days on e8821c1b, no SK6 restart because < 33 days, SK4 over days 29-32 only). The head's long-horizon behaviour (one long-lived reader per set, R-013's O(rows) rebuild every production day, 100 days of built-in retirements, the SK4 mappings) is unmeasured. | orchestra/perf/P5-G5.8-soak.md:3 (commit 8afbc759); orchestra/perf/P5-P3a-bl-identity-soak.md:33-78 | new; Phase 5b 100-day soak is already ordered by D-224 (1) |
| A20 | minor | 9 | A NumPy DeprecationWarning ("'generic' unit for NumPy timedelta is deprecated, and will raise an error in the future") is raised on the GPU resume path (the CK13 X resumed run, not the unbroken run). Under BL10 (8)'s CK13 exemption it is now neither compared nor raised; a NumPy release that turns it into an error would break GPU restarts. Source line not located by the auditor (no unit-less `np.timedelta64(` in src/parcels). | ~/.orchestra-results/stream/0000000330 (failure message of gpu_restart[142], [143]); test_g42d_builtin_lifetime_gpu.py:193 | new; Phase 5b note |
| A21 | minor | 10 | P5-T4q ran an unlocked pytest that overlapped a kelpstep suite (96 MB free, swap in use, 78.5 % iowait; memory rule breach, killed), and its run #318 measured the wrong checkout (orchestra/bin/run takes the checkout from the cwd; main 88695b7b instead of t4q-fix). The conductor's G0.1 pair run 4 (0000000349) overlapped P5-T4t's GPU run. All recorded; none is gate evidence. | orchestra/reports/P5-T4q-test-engineer.md (Notes; conductor addendum run 4); orchestra/bin/run:14 | judged, not fixed |
| A22 | minor | 6, 10 | Contract text 551730c0 (D-219 (1), (2), D-224 (2)) and the conductor-ordered loosening it now covers (T4s: GPU CK13 restart exempt from warning equality, d298e052, which the T4s report itself calls "a relaxation") were committed before the human's approval of the text; D-225 says it is "presented to the human with the phase gate". The rulings are the human's (D-219, D-224); the exemption of the GPU CK13 comparison was the conductor's application of them. | DECISIONS.md D-225; orchestra/reports/P5-T4s-test-engineer.md; tolerances.yaml P5b.G4.2d gpu_restart ("Warnings are not compared ... added 2026-12-12, P5-T1z") | pending human approval at the gate |
| A23 | minor | 10 | Agents at turn limits and reports written by the conductor: P5-B4b (turn limit, relaunched), P5-B4d stopped at its 80-turn limit before hand-back (commit and report section complete); P5-T4r's report and orchestra/perf/P5-G4.2c-order.md were written by the conductor from hand-backs (guard keeps orchestra/perf/ from the test-engineer). The auditor checked G4.2c's figures against the scratch results files: they match. | orchestra/reports/P5-B4-integration-engineer.md:23-36, 83; orchestra/reports/P5-T4r-test-engineer.md:1; orchestra/perf/P5-G4.2c-order.md:3-4 | judged, not fixed |
| A24 | minor | 10 | Perf wall times include lock wait: P5-P4's 2M month wall 1,762 s of which 1,151 s lock wait (1M 592 of 947 s); prof32 58 % and bl32 92 % of wall_total_s were machine-lock wait (conductor addendum). The rate metrics (execute loop) are unaffected and the waits are disclosed, but wall_total_s is not comparable across runs until D-222's field exists. | orchestra/perf/P5-P4-final-ladder.md ("lock wait (s)" column); orchestra/perf/P5-P3a-bl-identity-soak.md:131-142 | accepted by D-222 (field deferred to Phase 5b) |
| A25 | minor | 10 | Ordering: report gate G4.2c (AC4, "once per phase") was not run before the gate sets and was found missing only at STATUS 16:25; the gate sets at eebdf70c and 0e61dbeb were written with G4.2c REPORT and no file. It now exists (A14). Also the Q3 option was first put to the human in a form that was not runnable (PYTHONTRACEMALLOC alone takes no snapshot; corrected as Q3b, D-223). | STATUS.md 2026-12-12 16:25, 20:35; DECISIONS.md D-223 | judged, not fixed |

## Checklist

### 1. Performance changes vs PW1-PW10, PW3 (D-196), PW8, BC13

Merged code changes after gate-P4 that touch the GPU / KELP run path (git log gate-P4..eebdf70c -- src bench tools):
P5-B1/B1b (GB5 move, d2db2bd6), P5-B2 (ea6d5aee), PW5 (c24cfb8c), reader fix (a99f3811), PW10 (f5d23bbf), built-in
lifetime (eebdf70c = 51a4ae22 + e628a3cb + lifetime_s stub). B1/B2 precede the BC8 re-check (C = 4e8eb57e) and are not
performance changes. Nothing from PW4, PW6, PW7, PW9 is merged (D-217 moved them to Phase 5b); no PW-row "not allowed"
change found in the diffs read.

| change | BC13 pair | D-196 coastal identity (layout c, 100k, 10 d, vs 4e8eb57e ref) | PW3 gate results |
|---|---|---|---|
| PW5 c24cfb8c (cand 33d7b800) | P5-P2a: 1M 328.03 -> 257.54 ns (C/B 0.785, ν 0.026: gain), 2M 0.775, 100k 1.091 inside ν 0.285 -> BC13 (6) met (orchestra/perf/P5-P2a-pw5-pair.md) | identical (identity_ref/pw5_identity.json, fork_commit 33d7b800, dirty false, 700,000 rows each, verdict "identical") | gates-P4a/P4/P5a-c24cfb8cc8.json PASS; gates-P5-c24cfb8cc8.json G5.7 FAIL by the F-B tests only (D-196 weekend exception, F-B not yet in); G5.7 PASS at every later merge (f5d23bbf, eebdf70c) |
| PW10 f5d23bbf (cand 35518f91) | P5-P2c: 1M 240.74 -> 227.39 (C/B 0.945, ν 0.027: gain 5.5 %), 100k 0.968, 2M 0.952 (ν 0.020) -> met (P5-G5.6-bench-case2.md:434-451) | identical (pw10_identity.json, 35518f91, dirty false) | gates-P4a/P4/P5a/P5-f5d23bbf48.json all PASS; P5b at f5d23bbf: G2.3c PASS (kelpstep 0000000326), G3.1b / G4.2d FAIL as expected before BL (D-203 (ii) requires only G2.3c) |
| built-in lifetime eebdf70c | not judged by BC13 (OPEN-113 (a), v1.79 F6: probe has no lifetime kernel); informational pair P5-P3b/c: 100k -2.34 %, 1M -2.69 %, 2M +0.36 % (ν_B 2.66 %) (P5-P3a report addendum) | lifetime OFF: identical (bl_identity.json, cand e8821c1b, fork_dirty true = lifetime_s stub uncommitted; `git diff e8821c1b eebdf70c -- src bench` = only src/parcels/kelp/run/interfaces.py, the stub). Lifetime ON identity is G3.1b / G4.2d (item 2) | gates-P5b/P5a/P5/P4a/P4-eebdf70ced.json all PASS (P5b 3/3; P5a 9 PASS + G4.2c REPORT; P5 4 PASS + 4 REPORT) |
| reader fix a99f3811 | not a P5-B3 change (D-212: defect fix under CX5 / RT4); no pair | no own run (A2); transitively identical via bl_identity (e8821c1b contains a99f3811) | not run at a99f3811 itself; P4a/P4/P5a/P5 PASS at f5d23bbf (its child, adds only PW10) |

PW8 cumulative factor: P5-P4 (final ladder) report is not present at audit time (orchestra/perf has no P5-P4-final-ladder.md).
Its brief (orchestra/briefs/P5-P4-perf-runner-final-ladder.md:3, 23-24) reads the factor against G5.6 section 4
(276.18 / 253.44 / 251.34 ns, the 425a16e1 early-baseline months), which is BC8 as fixed by the re-check: the re-check
(P5-G5.6-bench-case2.md:417-432) found all three N in band (ν 0.247 / 0.033 / 0.035), so the early baseline stands. The
basis is right; the figure itself is for session 2 to read once P5-P4 is written.

Item 1 result: each merged tuning change has its BC13 pair or the stated reason (BL: OPEN-113 (a)), a D-196 identity
"identical" and its PW3 gate set at the merge commit. Issues A1-A5 (all minor).

Cross-reference (P5-AUD2): A1 accepted by D-224 (3), A2 by D-224 (4). PW8 figure read: P5-P4 (eebdf70c, src = 0e61dbeb's)
gives 243.24 / 182.51 / 186.46 ns (ns_per_particle_step_loop, the metric of G5.6 section 4, so the basis matches),
factor 1.14 / 1.39 / 1.35 against BC8: target 2-3x missed, a goal not a gate; the "why" PW8 asks for and the layout (b)
probe's metric mix are A17. The gate sets re-ran at 0e61dbeb (item 7) with src unchanged, so the PW3 column stands.

### 2. Built-in lifetime bitwise identity (BL1-BL11, K5 (6a), BL10)

What the gate tests compare (tests/contract/runloop/_bl.py, shared by G3.1b and G4.2d):
- `run_problems` (_bl.py:388-429): at every observed boundary `dump_problems` compares every `soa__*` column of every slot,
  Parcels' particle data (all arrays but `age`, order included), `_pos64`, clock and release queue by dtype + shape + bytes
  (_bl.py:343-367, NaN by bit pattern); `rows_problems` compares each call's output file row group by row group, every
  column but `age`, types and row order, bitwise (_bl.py:370-385); the execute return value; the retirement boundary per
  particle_id; the error of an expect_error run; and (D-219) the recorded warning lists (category, text, order).
- The plan (_bl.py:180-193, docstring l. 21-23) adds single-step calls ending at n_del and n_del + 1 for every retirement
  step, each with its own ParticleFile, so the state and the output rows right after each deletion step are observed.
  In BL-A n_del + 1 = 72 d + 144 is 4 h-aligned (rows at the first output time after the deletion are compared); BL-B
  (K_T 145) puts the deletion off the output grid; BL-C retires in the release step.
- Independent of the reference: `expected_retirement_problems` (_bl.py:322-340) checks per particle_id that the slot is
  RETIRED after step r + K_T - 1, with K_T from `first_k` (validated against the contract's KT_TABLE, test l. 237-245);
  it is asserted on Y (the Python LifetimeRef run) and on X (test_g31b l. 274-285; test_g42d l. 104-105).
  `test_retirement_step_short_runs_K_T` (l. 254-270) checks ACTIVE after K_T - 2 and RETIRED plus `len(pset) == 0` after
  K_T - 1. A built-in that deletes one step late in both runs therefore fails.
- K5 (6a) ordering: BL-E has a listed user kernel after the lifetime; X vs Y bitwise in z covers "(6a) behaves as a
  kernel listed right after AdvectionRK4_3D_KELP and before every listed user kernel".
- Restarts: CPU (test_g31b l. 379-398): X resumed vs X unbroken (CK13, warnings not compared, D-219 exemption, a19b69e7)
  and Y resumed vs X resumed; GPU (test_g42d l. 184-195): X resumed vs X unbroken only. Legacy checkpoints: F-C (CPU,
  l. 412-453) and F-G i1 (GPU, test_g42d l. 232) resume bitwise with lifetime_s None (D-209).
- CPU vs GPU: test_cpu_gpu_bookkeeping (l. 109-128) slot_state, particle_id per day boundary and retirement boundaries
  equal (BL6); positions are left to P4.G4.1 as BL10 states.

Evidence at eebdf70c: runloop 0000000340 (187 passed, exitstatus 0, 66 g31b lines, none skipped); stream 0000000341
(183 passed; every G4.2d node passed: gpu_identity[A,B,D,E], bookkeeping, sync_points, host_work, gpu_restart[142,143],
legacy). Before the T4p / T4s warning rules the same candidate failed 14 G3.1b (CPU) and 2 G4.2d (GPU CK13) tests
(STATUS.md 2026-12-11 21:45 .. 2026-12-12 13:15), so the warning comparison is live.

Gaps: A6 (GPU identity without BL-C, BL-F), A7 (BL5 O(rows) cache rebuild when ACTIVE slots remain: unrecorded, not
covered by host_work). The GPU restart test does not compare Y resumed (CPU does); tolerances P5b.G4.2d gpu_restart
asks only CK13 (1)-(4), so no issue beyond noting it.

Item 2 result: bitwise identity with the Python Lifetime kernel is proved on CPU (all seven scenarios) and on GPU for
A, B, D, E, for every SoA column, Parcels arrays, positions, statuses, retirement steps, return values and output rows,
with an independent retirement-step rule that catches a uniformly late deletion. Issues A6, A7 (minor).

Cross-reference (P5-AUD2): A6 resolved by P5-T4t (0e61dbeb): gpu_identity now runs A, B, C, D, E, F1 (BL-F = F1: 100
particles at t = 0, T = 1 day, one execute over 2 days, _bl.py:160-163) and asserts equal clocks after the last call and,
for F1, no ACTIVE slot and clock 72 (test_g42d l. 106-112, mirroring test_g31b l. 310-312, 331); stream 0000000354
185/185 incl. gpu_identity[C] and [F1]. So the GPU now shows bitwise identity for all six BL10 scenarios and BL5's
GPU-only loop stop. A7 recorded as RISKS R-013 (D-224 (6)).

### 3. Reader fix (RL1-RL8, RT4, D-213..D-216, D-220, OPEN-118), SK4

Code read at eebdf70c (src/parcels/gpu/device/_device.py, src/parcels/gpu/cuda/_context.py, device/interfaces.py):
- RL1 registry: `_READER_REGISTRY` under `_READER_LOCK`; pruning keeps every entry that is stuck OR whose thread is alive
  (`_join_entries`, `_register_reader`): an entry is dropped only when its thread has actually left. A "registry
  cleared, thread never joined" build would also fail T2 (test_g42e l. 130, 138: no live `parcels-kelp-prefetch` thread
  after the check, read from `threading.enumerate()`, not from the registry).
- RL2 finalizer: `weakref.finalize(self, _finalize_set, self._reader_box)`; the box holds the entry, never the set;
  join bounded by READER_JOIN_TIMEOUT_S = 120.0; on timeout `_mark_stuck` sets the sticky flag and `_emit_error` writes
  one ERROR record and the same text to stderr (E1).
- RL3 `ensure_reader_threads_stopped()`: refuse if stuck; else ask every live entry to leave, one shared 120 s
  deadline, mark stuck and raise. No CUDA import (T4).
- Stop/cancel race: the stop token is honoured only if `stop` is set and the queue is empty (`_reader_loop`);
  `begin_execute` cancels a pending stop under the same lock or starts a new thread when `exited` is set: no lost read,
  no silent exit.
- RL5 refusals: `_refuse_if_stuck()` at `setup_gpu_set` (before the serial number and any allocation) and at
  `begin_execute`.
- RL6 exit handler: registered with `atexit` at the first thread start, i.e. after the set's `weakref.finalize` was
  created, so it runs before finalize's own exit pass (LIFO); joins non-stuck live entries; any stuck entry -> E3 on
  stderr, flush, `os._exit(70)` (also when the stuck thread has left since: OPEN-118 (c)). Reader threads are
  `daemon=True`, so an idle long-lived reader cannot block `threading._shutdown` before atexit runs.
- RL7 wrappers (B5, 44587c44): the diff adds only the `ensure_reader_threads_stopped()` call at the top of both
  `Context.reset` and `Device.reset` wrappers and the W1 paragraph in the docstrings; the retire-on-Device.reset /
  not-on-Context.reset behaviour predates it (P5-B1 AC3). The hook is installed by `ensure_live_context()`, which
  `setup_gpu_set` calls before any reader thread exists, so `numba.cuda.close()` (Device.reset) cannot bypass the
  refusal. T5 checks W1 byte-exact (D-219) and unchanged wrapper behaviour without a reader.
- RL4 closers: T3's AST scan with exactly one exemption, `g42e_child.py::run_stuck` (the close that must be refused),
  accepted by the conductor (STATUS 2026-12-11 18:45).
Can a stuck thread be hidden? Not found: stuck is sticky, refusals read it before any work, exit ends with 70, the
finalizer cannot raise but logs ERROR + stderr. Residual (by contract, not issues): a finalizer may block the thread that
triggers GC for up to 120 s; `os._exit(70)` skips other atexit handlers (open output files are not closed).
Evidence: gpu 0000000344 (271 passed incl. G4.2e T1-T5); gates-P5a-eebdf70ced.json G4.2e PASS.

SK4: fix 4b252892 acceptance 5/5 (stream 298, 300, 302, 304, 306) vs no-fix control 4/5 (299 failed at 121.4 MB),
STATUS 2026-12-12 04:20; earlier fix variants failed 254, 259, 289 (STATUS 2026-12-11, 2026-12-12 00:20). The open
explanation (two ~860 MB anonymous mappings; arenas, threads, pinned / device memory and file mappings ruled out by
P5-B4c) is recorded as open in D-219 (4) and D-223 and the tracemalloc soak deferred to Phase 5b; not in RISKS.md (A9).
Is SK4 sound? As a leak detector, no (A8): it fails on unchanged code and the 5/5-vs-4/5 acceptance cannot tell the two
arms apart; it is sound only as a coarse ceiling. At eebdf70c it passed (0000000341: max drift 24.5 MB from the day
10-12 baseline, slope 0.57 MB/day; the old day-3 figure would be 109.9 MB, see item 4).

Item 3 result: the reader-thread rules RL1-RL7 are implemented as written and tested by T1-T5, and I found no way to
hide a stuck thread. SK4 issues A8 (major: the gate does not discriminate and the cause is open) and A9 (minor).

Cross-reference (P5-AUD2): A8 accepted by D-224 (1) (known limitation; Phase 5b stronger check); A9 resolved by the R-012
rewrite. At 0e61dbeb: gpu 0000000357 271/271 incl. G4.2e; SK4 in stream 0000000354 max drift 29.3 MB, slope 0.82 MB/day
(old rule 112.7 MB). New finding tied to the reader fix's lifecycle (D-220): A14 (G4.2c, a set whose execute raised
keeps its reader thread and pinned staging until the set is collected).

### 4. Frozen-test changes since 9ad64054

Commits (`git log 9ad64054..eebdf70c -- tests/`): fdbc81ab T4e, 8e7f2fef T4f, af83116b T4g, 2f66d419 T4h, 92bdb157 T4i,
1008fc87 T4j, 14635059 / 905b8db9 (golden F-B), 03bc47f5 T4k, e5da1ba9 T4l, 48e8a5f1 (T4m2, moved off main), fe1fb3b1
T4n, 53215140 T4o, a19b69e7 T4p, 02371d78 T4r, d298e052 T4s. tests/check.py is unchanged. No `skip`, `xfail`,
`importorskip`, `filterwarnings`, `rtol` / `atol` / `allclose` / `approx` was added (grep of the added lines). Expected ids:
only additions, except the SK4 id renamed (old removed, new added, 2f66d419); `p2lib.need` fails, never skips (p2lib.py:51-56).

Changes to tests that existed at the freeze:

| test / helper | before -> after | reason | vs the contract rows cited | plausible wrong impl. that now passes |
|---|---|---|---|---|
| kelpstep/test_g23b l. 73 (fdbc81ab) | `c6.endswith("device=cpu")` -> `"device=cpu" in c6.split()` | D-180 B, D-182 (v1.72 AO2 appends ` output_mode=`) | EQUIVALENT to DM5 as amended (position no longer fixed by contract) | a line with `device=cpu` not last: allowed by AO2 |
| runloop/_forcing.py `fieldset_from_files`, test_g33b (8e7f2fef) | fillna dropped encoding["source"]; now kept; g33b runs on that fieldset; AC12 write-time WARNING test added | D-183, D-185 (AC12 (i) path source) | STRICTER (the identity check now has paths to compare; new WARNING test) | none found |
| stream/test_g54 SK4 + _looplib (2f66d419) | max over d >= 3 of RSS(d) - RSS(3) <= 100 MB -> B = median RSS(10..12); max over d = 10..32 of RSS(d) - B <= 100 MB AND 29 s <= 100 MB; every day 10..32 sampled | D-190 (OPEN-109 (e), human) | LOOSER for growth before day 10 (planted "ramp": 100 MB over days 3-10 passes), STRICTER for a steady rate (planted "rate" 4 MB/day fails by the slope); approved contract change, abs unchanged | a leak that saturates before day 10; at eebdf70c the old figure is 109.9 MB (A11) |
| gpu/_g43lib.py `module_file` (a19b69e7) | find_spec None -> silently skipped (any non-module name under a package); find_spec raising -> crash | D-219 (1) (human) | STRICTER: a name that resolves to nothing now fails loudly; the only new skip is an attribute of a parent that imports fine, whose module is still scanned (self-test l. 131-158) | none found |
| runloop/_bl.py run_plan / run_problems, test_g31b (a19b69e7) | in-process runs under pyproject `filterwarnings = error`: any warning aborted the run (the stock ParticleSetWarning made 14 G3.1b tests fail for every implementation) -> warnings recorded and required equal X vs Y | D-219 (2) (human) | vs the frozen test LOOSER (a warning raised identically by both runs no longer fails); vs BL10 (no warning clause) STRICTER; planted text / category / missing / extra warning cases (test l. 223-235) | a spurious warning emitted by code shared by X and Y |
| CK13 restart compare_warnings=False: CPU test_g31b l. 387 (a19b69e7), GPU test_g42d l. 193 (d298e052) | CPU: was aborted by any warning -> warnings not compared; GPU: before T4p the child results had no warnings key, so nothing was compared; T4p made it compared (2 failures on DeprecationWarnings, stream 0000000330), T4s returned it to not compared | P5-T4p design (CPU), conductor's T4s ruling (GPU), under D-219 | CK13 (1)-(4) has no warning clause: EQUIVALENT to the contract; GPU net EQUIVALENT to the frozen file; CPU LOOSER than the accidental filterwarnings strictness | a resumed run raising a warning the unbroken run does not (e.g. a resume-only WARNING) |
| gpu/_gpulib.release_parent_context, gpu/conftest, stream/conftest, test_g44_soa l. 223, g44a_child l. 86 (53215140) | close without check -> `getattr(di, "ensure_reader_threads_stopped", lambda: None)()` before `numba.cuda.close()` | D-213, D-215 (1) | STRICTER (RL4). The `lambda: None` fallback is dead once the name exists; its removal would still fail T2 / T4 (test_g42e l. 119, 313) | none |
| gpu/test_g42e T5 W1 match (a19b69e7) | whitespace-normalised -> byte-exact | D-219, conductor ruling 2026-12-11 18:45 | STRICTER | none |
| stream/_bllib.run_python_child, test_g42d legacy (02371d78) | + `ensure_live_context()` after each child | D-210, D-211 (context loss of the suite) | EQUIVALENT (no assertion changed) | none |

New test files after the freeze (each failing on the code of its day, item 5): test_pw5_tables.py (T4i), test_g23c
(T4k / T4n), test_g31b, test_g42d, _bl.py, _bllib.py, bl_driver.py, g42d_child.py (T4k, T4l), test_g42e + g42e_child.py
(T4o), the G4.3 scan self-test (T4p).

Did any change loosen a check? Yes, three, each against the frozen test, none against an approved contract row:
(1) SK4 (D-190, approved contract change; A11); (2) G3.1b warnings: from "no warning at all" (an accident of
`filterwarnings = error` that no correct build could pass) to "equal warnings" (D-219 (2), human); (3) the CPU CK13
restart no longer sees warnings (test-engineer / conductor, under D-219; CK13 has no warning clause). None without an
approved decision, so none is major by the brief's rule; A10 records that D-219 is not in the contract text.

Item 4 result: every change traced to a decision; one approved contract loosening (SK4) that the phase head depends on
(A11), D-219 rules missing from the contract (A10). No unapproved loosening.

Cross-reference (P5-AUD2): one more frozen-test change after eebdf70c, 0e61dbeb (P5-T4t, D-224 (2)):
test_g42d ID_SCENARIOS ["A","B","D","E"] -> ["A","B","C","D","E","F1"] and, in the identity test, an added clock
equality and (F1) an emptied-set / clock-72 assertion; expected_ids/stream.json 183 -> 185 (two ids added, none removed);
comparison code (_bl.run_problems, abs 0 / rel 0) unchanged. STRICTER against the frozen file and against the amended
tolerance text; no skip / xfail / tolerance added (diff read in full). A10 resolved by 551730c0 (D-225): D-219 (1), (2)
and the CK13 exemption are now contract text (BL10 (8)); pending the human's approval at the gate (A22).

### 5. Tests can fail and exercise their claims

No scratch mutation run was made: the brief forbids runs while the machine measures (P5-A rules); the evidence below is
the recorded stub failures, failures of real candidates, and the in-file planted-mutant tests that passed at eebdf70c.

Stub-failure records (results files, all "dirty-main" runs of the day's main + the new files):

| gate / tests | failed on the stubs | mode | can fail now (evidence) |
|---|---|---|---|
| P5a G4.4b test_pw5_tables (T4i) | gpu 0000000209: 2 failed, 263 passed | AttributeError (no pw5_table_mismatches); plan lacks pw5.node_sc | static_bytes yes; table_identity weakly (A12) |
| P5b G2.3c (T4k, T4n) | kelpstep 0000000246: 1 failed (speed ratio 1.02 > 0.1), 52 passed | parity tests compare a verbatim copy with the unchanged function, so pass by design (D-207) | planted-mutant / overflow tests (test_the_comparison_sees_planted_differences..., test_the_overflow_comparison_sees_a_planted_difference) passed in 0000000339 |
| P5b G3.1b (T4k) | runloop 0000000228: 57 failed, 0 passed | `unknown key 'lifetime_s'` (C2) at setup | comparator: test_the_comparison_is_not_blind passed in 0000000340 (ulp, retirement boundary, output value, NaN payload, 4 warning plants); on a real build: 14 failures on bl-proof before T4p (STATUS 2026-12-11 23:55) |
| P5b G3.1b / G4.2d legacy (T4l) | runloop 0000000232: 1 failed; stream 0000000234: 1 failed | bitwise part passes, fails at the lifetime_s field (by design: the old checkpoint must resume as before) | the bitwise part is the F-C / F-G comparison already used by P4 gates |
| P5b G4.2d (T4k) | 9/9 failed by unknown key (P5-T4k report l. 15; the 10 with legacy in stream 0000000253, 0000000310, 0000000311) | setup | host_work failed on a real build (0000000278, 222 calls >= 1e6, fixed by e628a3cb, 0000000279); CK13 warnings failed on a real build (0000000330) |
| P5a G4.2e T1-T5 (T4o) | gpu 0000000263 (T2, T3, T4: 3 failed), 0000000267 (T1, T5: 2 failed) | AttributeError / wrapper placement; the stub tree's T1 child showed the reader alive after gc (no join) | T2 reads `threading.enumerate()`, so a "registry cleared, thread not joined" build fails |
| G4.3 scan self-test (T4p) | first assertion fails on the old lib (P5-T4p report l. 14) | ModuleNotFoundError from find_spec | passed in gpu 0000000344 |
| P5.G5.4 SK4 rule (T4h) | helper tests cannot fail on stubs (planted data; P5-T4h report l. 13, a recorded deviation) | - | the gate test failed on real runs (254, 259, 289, 299) |

Plausible wrong implementations checked against the tests:
- Built-in lifetime deleting one step late in both runs: fails `expected_retirement_problems` (independent r + K_T - 1
  rule) and `test_retirement_step_short_runs_K_T` (item 2). The rule function itself has no planted test, but the
  short-run test is an independent second check.
- Reader thread never joined but registry cleared: fails T2 (live thread found by name) and T1 (thread alive after gc
  must make the check raise).
- Warnings compared after filtering both to empty: unequal lists are reported (planted cases incl. one side empty); both
  sides empty through a dead capture is not caught (A13).
- PW5 tables built from a wrong expression: passes G4.4b (A12); caught by G4.2b / D-196 identity.
- PW10 with a different outcome outside the (iv) input table: not tested beyond the contract's table; by contract.
- GPU-only BL5 loop stop on an emptied set: not tested on the GPU (A6).

Item 5 result: every P5 / P5a / P5b test added in the phase failed on the code of its day by its stated mode (or by
design for G2.3c parity, D-207, and the SK4 helpers, T4h deviation), and the comparators carry planted-mutant tests that
pass at eebdf70c. Weak spots: A12 (G4.4b self-comparison), A13 (no warning-capture liveness), A6 (GPU BL-C / BL-F).

Cross-reference (P5-AUD2): the two T4t ids (gpu_identity[C], [F1]) were added after the implementation was merged, so
they never failed on stubs (P5-T4t report: "Stub run not done: src is the real implementation"); they passed on the real
build (stream 0000000348 dirty, 0000000354 gate). To show they can fail, the auditor ran one scratch script outside the
repo (/tmp/claude-1000/s/569036504336/scratchpad/mut/f1_mut.py, through orchestra/bin/run; imports _bl only, no data,
no GPU) on synthetic F1 records: correct record (clock 72, all 100 RETIRED) -> 0 retirement problems and the T4t
assertions pass; mutated "late by one" (clock 73), "never stops" (clock 144), "early" (clock 71) -> 100 retirement
problems each and the clock assertion fails, also when X and Y carry the same mutation (common mode); "one slot left
ACTIVE" -> 1 retirement problem and the F1 assertion fails. K_T(F1) = 72, K_T(C) = 1 as the contract table. So the new
assertions and the independent rule catch a common-mode wrong built-in on BL-C / BL-F. A6 resolved; the "GPU-only BL5
loop stop" bullet above is now tested.

### 6. Manifests and edit history

- `python3 -I orchestra/bin/verify_manifests.py check` -> "manifests OK", exit 0 (also through orchestra/bin/run). Scopes:
  infra (orchestra/bin, .claude agents / settings, ORCHESTRA.md), tests (tests/contract/**, tests/check.py,
  orchestra/contracts/**, tests/conftest.py, pyproject.toml), golden (~/data/golden/**), each also reporting unlisted
  files (verify_manifests.py:1-12, 30-41). Since 0e61dbeb no file of those scopes changed, so the manifests were OK at the
  phase head too.
- Re-freezes since gate-P4 (`git log gate-P4..HEAD -- tests/MANIFEST.sha256 tests/golden/MANIFEST.sha256
  orchestra/bin/INFRA.sha256`): 4255522b (P5-T3b), 837d0713 (golden F-W, F-G), 9ad64054 (freeze), fdbc81ab, 8e7f2fef,
  af83116b, 2f66d419, 92bdb157, 3421827f (infra), 1008fc87, 14635059 / 905b8db9 (golden F-B), 03bc47f5, e5da1ba9,
  fe1fb3b1, 53215140, a19b69e7, 02371d78, d298e052, 0e61dbeb. Each names its task and decision (item 4 table; T4t =
  D-224 (2)). The infra change 3421827f (perf-runner lock rule, lock.py bounded wait, guard read-only fixes; INFRA.sha256)
  is the human's, recorded in DECISIONS.md:3276.
- Contract commits since gate-P4 (`git log gate-P4..HEAD -- orchestra/contracts`, 22 commits, e93d616a .. 551730c0): each
  names a decision (D-160..D-169, D-170..D-177, D-180/181, D-183..D-185, OPEN-109 / D-190 / D-191, D-196 / D-197, D-200,
  D-201, D-202, D-203 / D-204 / D-205, D-206 / D-208, D-209, D-213 / D-214, D-216, D-219 / D-224 / D-225). Proposals
  committed "pending human" (409d6428 P5-T1s, 10f4a552 P5-T1t, a713e14e OPEN-109) were approved later (D-202, D-190);
  551730c0 records the human's own rulings and is shown to the human at the gate (D-225; A22).
- No tolerance number or gate changed outside approved decisions: `git diff gate-P4..HEAD -- tolerances.yaml` removes
  only two non-comment lines, both quantity text (the P4.G4.3 source_scan sentence end, D-219 (1) / P5-T1z; the
  test_g23b C6-field sentence, D-180 / D-182); no abs / rel / threshold / horizon line removed or changed. gates.yaml:
  599 insertions, 2 deletions, both text (the header comment line and the gpu suite note, each extended); no existing P0-P4
  gate's suite / tests / kind changed. `git diff eebdf70c..0e61dbeb -- orchestra/contracts` (read in full): only dated
  sentences with the old text as "was" (FK11 (3) note, BL10 (8), tolerance quantity texts of P4.G4.3 source_scan,
  P5b.G3.1b cpu_identity / cpu_restart, P5b.G4.2d gpu_identity / gpu_restart) and the scenario list of gpu_identity
  (BL-A, B, D, E -> BL-A..F), which matches BL10's "(CPU and GPU)" approved on 2026-12-11 (D-202); no number.
- D-205 stubs applied in merge commits, compared line by line with the archived diffs:
  `git diff ed2e8656 a99f3811 -- src/parcels/gpu/device/interfaces.py` (31 changed lines) equals
  orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff; `git diff f1c8ecc6 eebdf70c --
  src/parcels/kelp/run/interfaces.py` (21 changed lines) equals orchestra/archive/P5-T1x-stub-lifetime_s.diff (the T1v
  diff is its subset, T1x adds the D-209 docstrings). The branch heads differ from the merges only by those stubs where
  the branch already contained main (`git diff 4b252892 a99f3811 -- src bench tools` = the RL8 stub only). The BL branch
  head e628a3cb predates the reader fix and PW10 (`git diff e628a3cb eebdf70c -- src` adds them); what was tested before
  the merge was the trial merge e8821c1b (`git diff e8821c1b eebdf70c -- src bench tools` = the lifetime_s stub only,
  applied uncommitted there, fork_dirty true in bl_identity / bl32), and every gate set ran at the merge commit itself
  (eebdf70c, then 0e61dbeb), so the tested code is the merged code.
- Golden F-B approval (D-204): ~/data/golden/p5/cpu_boundary/PROVENANCE.md "Approval and scope (D-204)" states the
  human's scope (status codes, start band, boundary counts independently checked; traj.parquet and final_state positions
  regression-only), written by 905b8db9 and frozen in tests/golden/MANIFEST.sha256 (5 cpu_boundary files listed). The
  re-lock D-204 deferred is done: `lsattr` shows the immutable flag on ~/data/golden/p5, cpu_boundary/ and each file.

Item 6 result: manifests OK; every re-freeze and contract change traces to a decision; no tolerance number or gate
changed; the two D-205 stubs in the merge commits are line-identical to the archived, tested stubs; F-B approved and
re-locked. Issue: A22 (contract text 551730c0 awaiting the human's approval at the gate).

### 7. Gate evidence

Gate files at the phase head (~/.orchestra-results/gates-{P5b,P5a,P5,P4a,P4}-0e61dbebd1.json), read by script: each has
commit 0e61dbebd1, branch HEAD (detached worktree /home/danliba/bench-runs/gates-0e61dbeb), dirty false, mode canonical,
mode_reasons [], tree_fp e3b0c442... (sha256 of empty input: no diff, no untracked file). Every P gate PASS with empty
failing / missing / unexpected and no `rejected`; R gates listed as REPORT.

| suite | results | passed / total | exit | used by |
|---|---|---|---|---|
| kelpstep | 0000000352 | 295/295 | 0 | P4a G2.1b, G2.3b; P5a G2.1c; P5b G2.3c |
| runloop | 0000000353 | 187/187 | 0 | P4a G3.1a, G3.3a; P5a G3.3b; P5b G3.1b |
| stream | 0000000354 | 185/185 | 0 | P5a G4.2b, G4.3a, G4.4a; P5 G5.1, G5.3, G5.4, G5.7; P5b G4.2d |
| harness | 0000000355 | 76/77 | 1 | P4a G0.1b, G0.6b, G0.1c; P5a G0.1d |
| output | 0000000356 | 85/85 | 0 | P5a G3.2d |
| gpu | 0000000357 | 271/271 | 0 | P4 G4.1-G4.5; P5a G4.4b, G4.2e |

Each record: commit 0e61dbebd1, branch HEAD, dirty false, tree_fp equal at start and end, kexpr None, order collection,
dataset peru, no data / PYTEST_ADDOPTS variables, orchestra_env all None (no override), self_checks fork_from_checkout
true with fork_origin /home/danliba/bench-runs/gates-0e61dbeb/src/parcels/__init__.py (the gate worktree, not main or
another checkout), lockdir and prefix default. Expected ids: every record holds exactly its expected_ids set (script:
missing 0, extra 0; stream 185 incl. the T4t ids). Only one record per suite exists at 0e61dbeb, so no failed run was
superseded. The eebdf70c set (339-344) has the same properties (dirty false, canonical, fork from
/home/danliba/bench-runs/gates-eebdf70c); it is superseded by the 0e61dbeb set for the gate.

VERIFY (P5-V2, same worktree, clean, canonical): data 0000000358 35/35, mesh 0000000359 13/13, conversion 0000000360
183/183, wfield 0000000361 86/86; each exit 0, expected-id sets complete, same fork origin, no overrides. The data suite
includes G0.5 (derived manifest and provenance verify), so the derived data matched its manifest after the gate runs.
GPU in the records: RTX 2060, driver 621.40, CUDA driver 13.5 (stream, gpu).

Can `check.py gates` pass on stale, partial, dirty or other-data evidence? Read in tests/check.py:502-545 (reject_reason)
and 635-704 (gates): stale -> rejected unless commit, branch and tree fingerprint match (any uncommitted or untracked
change changes the fingerprint; a change during the run is caught by tree_fp_end); partial -> exitstatus must be 0 / 1
with tests present, `-k` / `-m` / `--deselect` / PYTEST_ADDOPTS runs are rejected, every expected id must be present and
"passed" (skipped and xfail outcomes count as failing, AC8), unknown ids are "unexpected"; dirty -> fingerprint;
other data -> dataset must be peru, no data variable, derived and golden manifest-file hashes must match; overrides ->
any override variable rejects a record in canonical mode, and the fork must come from the checkout (A7-1). Whole-suite
gates also require exit 0; subset gates (all harness gates here) judge only their ids, which is how 355's exit 1 does not
affect G0.1b / G0.6b / G0.1c / G0.1d. Gaps: the gate does not check tests/MANIFEST.sha256 (A16); the derived / golden
data are checked through their manifest files only (content by G0.5 and verify_manifests, both clean here).

G0.1[data] (D-221): the failing id test_g01_timing.py::test_suite_under_limit_warm[data] belongs to gates.yaml P0 G0.1
only (harness gates in the five sets select test_g01b_*, test_g06b_*, test_g01c_*, test_g01d_*), so no Phase 4 / 5 gate
read it and none passed because of it; the D-221 ruling (known, pre-existing: main before the reader fix fails it too)
is consistent with gates.yaml. The timing investigation: P5-T4q (incomplete; history shows the bimodality since
2026-12-02 on unchanged commits) and the conductor's alternated pairs (0000000345-0000000351: warm nofix 122.2 FAIL /
23.1 / 35.9, fix 26.2 / 82.8 FAIL (not quiet) / 21.6) support "the reader fix adds no time" and an environmental cause;
the cause itself is not proven and G0.1 (a P0 gate) does not reproduce at the head (A15).

G4.2c (report gate, run by P5-V2 in scratch mode, results under /home/danliba/bench-runs/scratch-results-g42c, order
reversed recorded, same clean worktree; never canonical evidence by design): stream 185/185 no difference; gpu 270/271,
test_rt4_exactly_one_reader_thread_runs_during_a_run fails (A14). The conductor-written report matches the two results
files (counts, failing id, index 139, first / last ids).

Item 7 result: the gate evidence is clean, complete and canonical at 0e61dbeb for all five sets, with the fork imported
from the gate checkout; check.py rejects stale, partial, dirty, selected and other-data runs. Issues: A14 (major, AC4 not
met), A15 (G0.1, minor), A16 (minor).

### 8. Report gates (G4.2c, G5.2, G5.6, G5.8, G5.9)

- G4.2c (tolerances P5a.G4.2c: one reversed run each of gpu and stream; "any outcome difference is a finding for the
  human"; MERGE_SPEC AC4: "every test must pass as in canonical order"): complete as a report (commands, mode line, both
  results files, reversal confirmed, id sets identical); the finding is A14. Judgement: within RT4 / RL6 the product is
  allowed one live reader per live set, and the failing test samples process-wide; the preceding test in reversed order
  leaves a set whose execute raised, and since D-220 (`end_execute` a no-op, _device.py:774-777) its reader lives until
  that set is collected. That points at test isolation exposed by the reader fix (a deterministic order dependence, not a
  flake), but it was not re-run or probed, and AC4's requirement is unmet: major until the human rules.
- G5.2 (DW1-DW4): two runs at 4e8eb57e (warm 2M partner + cold-read 2M), late_count 0 in both, DW2 (4) cold read
  achieved (cold median 0.494 s > warm 0.358 s), wait_s non-zero at steps 1 / 84 / 156 (8-17 ms). Missing: DW3 margin, wait
  attribution, the DW2 (5) sentence, a measurement after the reader lifecycle change (A18). The head's month runs (P5-P4)
  show late_count 0, missing 0 at 1M and 2M.
- G5.6 (BC1-BC13, BR*): sections 1-12 + figure + BC8 re-check + PW10 pair; BC7 / BR4 environment block present (section
  9; also in 11.5 and 12.7); like-for-like caveats stated for KELP and the comparison fork (12.3 heading "not
  like-for-like"; figure caption). WY labels (D-172): internal heading "Wyatt Sieminski's fork (comparison candidate, not
  gated)" as D-172 keeps for orchestra/; the public copy docs/figures/g56-benchmark-case2.png and
  docs/figures/plot_g56_public.py use "WY GPU (comparison)"; README.md has no match for "wyatt" / "sieminski" (grep; the
  only docs/ matches are the plot scripts' internal contender keys). The public figure dates from 2026-12-05 (before tuning; "after tuning dashed (none yet)")
  and its script reads /home/danliba/bench-runs/case2/json, while P5-P4 wrote json-final/, so it will not pick up the
  final ladder without a path change (observation, no contract rule). BC13 pairs: PW5 in P5-P2a (A5), PW10 in G5.6, BL in
  P5-P3a (A4); BC13 (7) ladders folded into P5-P4 (A1, accepted). PW8 statement incomplete and the (b) probe line on
  mixed metrics (A17).
- G5.8 (SK1-SK9, D-191): complete for its commit: SK9 precheck, 100 days, SK2 capacity, SK3 0 B, SK4 soak reading with
  RSS(0..100), B, max part and day, s and 71 s, SK5 none, SK6 two restarts across the wrap with 0 differences, SK7 / SK8
  tables, DW3 reader times across wraps, flags verbatim (all false), environment. Lock-wait share: wall_total 9,537.9 s vs
  chain 9,516.9 s (about 21 s outside the chain), so not lock-dominated. But it is at 8afbc759 (src = 4e8eb57e), four
  merged changes before the head (A19).
- G5.9 (PW1): at 4e8eb57e via the tool checkout 07b3a125 (`git diff 4e8eb57e 07b3a125 -- src` empty, so the src imported
  is the named one); Nsight Compute not installed -> PW1's fallback (CUDA-event timing, static PTX count) stated with
  the reason; registers 164, spill 192 B, occupancy 37.5 %, bandwidth estimate, f64 share lower bounds 0.43-0.49 of kernel
  time with assumptions, listed-not-evaluated proxy, limiting resource, PW4-PW7 ranking. The "fma 1680 in PTX" anomaly
  was judged by the conductor (libdevice bodies after linking; MM2 / FK11 checked on the scan twin and the pre-link IR,
  P5-P1-2 report l. 14-20), consistent with DECISIONS.md:1403-1405; G4.3's IR / PTX scans pass at 0e61dbeb (gpu 0000000357:
  12 kernels, 14 signatures, 0 findings; fastmath False on every dispatcher, stream 0000000354).
- Lock-wait share (D-222, P5-P3a addendum): the addendum splits bl32 / prof32 wall into lock wait and run time; P5-P4
  records a lock-wait column per run. Rates (execute loop) are unaffected; wall figures need the column (A24).

Item 8 result: the report gates are present; G4.2c carries an unresolved AC4 finding (A14); G5.2 has DW3 / DW2 (5) gaps
(A18); G5.6 / PW8 lacks the target-miss explanation and mixes metrics in one line (A17, with A4 / A5); G5.8 and G5.9 are
complete for their commit, G5.8 predates four merged changes (A19). Labels and like-for-like caveats are in order.

### 9. Float64, GPU-only and long-horizon behaviour

- Float precision in the device path: the added src lines since gate-P4 use float32 only for stored record values
  (u, v, file W in slots / staging, widened exactly; _nemo.py kernel signatures "float32 (run path)") as RT4 / W9 state;
  the PW5 tables are float64 (`table_types()`: node_sc, elem_geom float64, _nemo.py:884-885); the built-in lifetime's
  schedule is int64 steps (_run.py:607) with K_T from float64 sums / rational arithmetic (_run.py:543). G4.3 (source,
  PTX, IR scans: no float32 cast of a float64 value, no fast flags, no fma in the parity arithmetic) and G4.3a pass at
  0e61dbeb. No float64 leak into a float32 path or float32 leak into the parity arithmetic found. The GPU math mode is
  the contract's (fastmath False, lto False, rn intrinsics); the one reported-not-gated probe (m2 plain: CPU 0x0, GPU
  0xbc30000000000000) is by contract (gpu 0000000357).
- VRAM headroom (RTX 2060, 6.44 GB): GS1 2M ledger peak 634.6 MB (0.141 of the bound), device-wide peak 1.76 GB
  (gpu 0000000357); final ladder 2M device peak minus baseline 662.7 MB (BC8 637.5 MB: +25 MB, PW5 tables); soak 2.475 M
  capacity 1.74 GB device used. Ample on this card for the Peru mesh. The PW5 tables scale with the mesh (176 B per
  element for elem_geom): a much larger mesh needs the planner (G4.4b static_bytes includes the tables), not this headroom.
- SK4 growth: A8 (accepted D-224 (1)); old-rule figure 112.7 MB at 0e61dbeb (A11). The bl32 soak at the BL candidate
  grew 4.74 -> 5.18 GB over 32 days; G5.8's 100-day soak at 8afbc759 fell after day 31 (6.21 -> 5.35 GB). Neither is the
  head (A19).
- What only real data, 100 days or another GPU would expose:
  (1) 100 days of the head: the long-lived reader per set, R-013's O(rows) rebuild every production day, built-in
      retirements of 100-day cohorts and the SK4 mappings were never run together beyond 32 days (A19).
  (2) A set whose execute raised keeps its reader thread and its two pinned staging buffers (3 x 29.1 MB each, RT4) until
      the set is collected; in an interactive session (sys.last_traceback) or a driver that retries in-process, failed
      sets can accumulate threads and pinned / device memory (A14's mechanism; within RT4 / RL6).
  (3) Real forcing: every soak and month loops the October M31 records (D-152 (1)); multi-month file lists, other
      months' NaN / land patterns and FILE W across real file boundaries are exercised only by the shorter suites.
  (4) Another GPU: bitwise CPU-GPU identity rests on rn intrinsics and libdevice, which should carry over; the
      performance conclusions (f64-bound at 1/32 rate, register-limited occupancy) are specific to CC 7.5 and do not.
  (5) A NumPy upgrade could turn the resume-path DeprecationWarning into an error (A20).
  (6) Built-in lifetime: lifetime_s up to 2^52 s accepted; K_T from exact arithmetic, so no float drift over long runs.
- Notes for Phase 5b: 100-day soak at the head with SK6 restarts and the built-in lifetime in production config (D-224
  (1)); the leak-rate check vs a no-fix control and the --tracemalloc option (D-223); the lock-wait field (D-222); fix or
  rule on A14 (process-wide thread count in test_g42_prefetch, or gc + ensure_reader_threads_stopped() before the
  sampled run); R-013's O(rows) per day measured on the soak; G0.1[data] cause (A15); the resume-path DeprecationWarning
  source (A20); G5.2 DW3 margin at the head (A18).

Item 9 result: no float64 / float32 leak and no math-mode deviation found; VRAM headroom ample on this card and mesh.
The open risks are long-horizon (A19, A8) and lifecycle (A14 (2)), plus A20.

### 10. Process deviations (judged, not fixed)

| deviation | judgement | id |
|---|---|---|
| P5-T4q unlocked pytest overlapping a kelpstep suite (96 MB free, swap, iowait 78.5 %) | memory-rule breach; killed by the agent; recorded; no evidence produced from it. Same report: run #318 measured main instead of the scratch worktree (cwd-based checkout selection of orchestra/bin/run) | A21 |
| Agents at turn limits (P5-B4b, P5-B4d) and reports written by the conductor (P5-T4r, P5-G4.2c-order.md) | work was complete in commits; conductor-written reports lose independence; I checked G4.2c's figures against the results files (match) | A23 |
| P5-P3c launched B r1 and C r1 about 3 min apart | harmless for the measurement: C r1's run.log shows "[lock] waiting for machine lock (exclusive ...)" then "got machine after 191 s", so the two probes serialized on the driver's exclusive lock; the rate metric excludes lock wait; the BL pair is informational (OPEN-113 (a)) | none |
| Conductor's T4s decision under D-219 (GPU CK13 exemption, d298e052) | a loosening of a frozen comparison ordered by the conductor; equivalent to CK13 (no warning clause) and mirrors the CPU test; now contract text (BL10 (8), 551730c0), pending the human at the gate | A22 |
| Q3 option stated wrongly then corrected (D-223) | the human first decided on a tracemalloc soak that could not produce snapshots as stated; corrected as Q3b; consequence only a deferral | A25 |
| orchestra-guard false positives | the guard refused read-only `python -c` reads of gates.yaml and of a results file in this session too (rule /orchestra/contracts/, /.orchestra-results); fails closed, workaround is a scratch script; it pushes agents toward scratch scripts, which the guard does not see. Infra item (STATUS 2026-12-05, 2026-12-11) | none (infra list) |
| Perf runs whose wall includes lock wait | disclosed (P5-P3a addendum, P5-P4 column); D-222 defers the field | A24 |
| G4.2c not run before the gate sets; G0.1 pair run 4 overlapped T4t's GPU run; P5-V2 attempt 1 blocked by a brief error (systemd-run) | ordering / brief errors by the conductor, each recorded and corrected; no evidence affected | A21, A25 |
| P5-P4 perf-runner read only the brief-named contract rows | led to the (b) probe metric mix (A17); the conductor noticed it in STATUS but did not correct the report | A17 |

Item 10 result: deviations are recorded and none changed gate evidence; the substantive ones are the memory-rule breach
and wrong-checkout run (A21), conductor-authored reports and loosening (A22, A23), and late G4.2c (A25).

## Verdict

**PASS-WITH-ISSUES.**

Basis: at the phase head 0e61dbeb (src = eebdf70c) every P gate of P5b, P5a, P5, P4a and P4 passes on clean, canonical,
complete evidence with the fork imported from the gate checkout (item 7); VERIFY passes on data, mesh, conversion and
wfield; manifests are OK, every contract change and re-freeze traces to a decision, no tolerance number or gate was
changed, and the merged stubs equal the archived ones (item 6); the built-in lifetime is bitwise identical to the Python
Lifetime kernel on CPU and, since P5-T4t, on GPU for all six BL10 scenarios (item 2); no float leak or math-mode
deviation (item 9). No blocker. Two major issues remain open or only accepted:

- A14 (major): G4.2c / AC4 not met: one gpu test fails in reversed order; probable test-isolation defect exposed by the
  reader fix's long-lived reader (D-220); needs a human ruling.
- A8 (major, accepted by D-224 (1)): SK4 cannot tell a leak from noise; the cause of the growth is open; Phase 5b check
  ordered.

Minor (23): A1 (accepted D-224 (3)), A2 (accepted D-224 (4)), A3, A4, A5, A6 (resolved by P5-T4t), A7 (recorded R-013),
A9 (resolved R-012), A10 (resolved 551730c0, pending approval), A11, A12, A13, A15 (accepted D-221), A16, A17, A18, A19,
A20, A21, A22, A23, A24 (accepted D-222), A25.

Still open without a ruling: A3, A4, A5, A11, A12, A13, A14, A16, A17, A18, A19, A20, A21-A23, A25. For the human at the
gate: A14 (rule), A22 (approve contract text 551730c0), A17 (PW8 "why" statement), and the Phase 5b list in item 9.
