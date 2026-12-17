# Phase 5X report — Wc gate work before Phase 6 (gates P4a, P4, P5a, P5, P5b, P5c on f323902c)

Conductor verdict (for the human checkpoint): **PASS-WITH-ISSUES**. Generated facts: PHASE-P5X.generated.md (attempts per
task), PHASE-P5X.gates.generated.md (gate tables, by code from the gates JSON). Audit: P5X-AUDIT.md (gate-auditor, opus
high; PASS-WITH-ISSUES; 0 blocker, 1 major, 7 minor, 10 notes).

## Gates (merge commit f323902c, clean tree, detached worktree ~/bench-runs/p5x-gates, laptop GTX 1060 sm_61)
| Group | P gates | R gates | Suites used (record) |
|---|---|---|---|
| P4a | 7/7 PASS | — | harness 18, kelpstep 19, runloop 20 |
| P4 | 5/5 PASS | G4.6, G4.7 | gpu 21 (274/274, 1,130 s) |
| P5a | 9/9 PASS | G4.2c | output 22 (85/85), stream 23 (185/185), + above |
| P5 | 4/4 PASS | G5.2, G5.6, G5.8, G5.9 | stream 23 |
| P5b | 3/3 PASS | — | kelpstep 19, runloop 20, stream 23 |
| P5c | 3/3 PASS | — | wfield 24 (92/92), gpu 21, kelpstep 19 |
31/31 P gates PASS. **Hardware-only (timing / throughput) misses: none** (G4.5 TM2 max ratio 0.988 within the D-234
rel 0.05).

### Known laptop path failures — listed separately, not real failures (D-264, PL-6)
kelpstep record 19 has exit status 1 from exactly two tests, both selected only by closed gate P2 G2.1, by no gate in
P4a-P5c: test_g21_golden_content::test_config_equals_golden_kelp_script_config and
::test_provenance_names_script_commit_and_input_hashes (golden KELP config records /home/danliba/..., compared as text
with /home/danli/...). Not caused by P5X-I3 (same failure at 667b2634). Test unchanged; fix after Phase 6.

## Report gates (conductor judgement)
G4.6, G4.7 (P4 perf), G4.2c (order), G5.2, G5.6, G5.8, G5.9 (P5 perf): reports unchanged from their accepted Phase 4 / 5
versions. Auditor: nothing in the 5X diff can move their numbers (only src change is load_run_config, outside the step
loop); G4.2c's reversed-order run predates the test switch and was not repeated at f323902c. Judged: ACCEPTED as
carried over, with two caveats: (1) re-running case2.py / soak.py / profile_g59.py as written is now refused (WD4,
intended); (2) WD4's required "first view on uncorrected W" label is missing from README.md and the G5.6 / G5.8 / G5.9
reports (audit m3) — doc fix proposed below.

## Audit findings and conductor disposition
- **M1 (major) F-G2 restart checkpoint stores /home/danli mesh path.** ~/data/golden/p5x/gpu_ref_fixw/restart_i/i1_ckpt.npz
  records /home/danli/data/derived/...; P5b G4.2d resumes it via ck13_driver without a mesh override and the resume
  refuses a missing mesh (_io.py:622-624). PASSES here; will FAIL on the RTX 2060 desktop unless /home/danli exists there.
  Same class as PL-6 (home path in golden data). Golden is frozen and immutable: needs the human. Proposed: widen PL-6 to
  "home paths in golden data" (F-G2 checkpoint + KELP config) and, before any desktop gate run, either create the
  /home/danli link on the desktop (as /home/danliba was linked here) or rebuild / patch via the oracle-keeper.
- m1 interfaces.py WD6 docstrings not updated for `parity` (architect-owned): architect task, after the checkpoint.
- m2 F-G2 built on the GTX 1060; G4.2b bitwise on the RTX 2060 compares across cards: record with M1 for the desktop.
- m3 WD4 label missing (README.md, G5.6 / G5.8 / G5.9): doc task (integration-engineer / perf-runner), after checkpoint.
- m4 laptop clock: perf_counter vs wall clock differ ~8% (WSL2); laptop timings not comparable with desktop: recorded.
- m5 path failures not listed separately in the generated gate tables: done in this report (generated file is code).
- m6 T7 guard workaround (Write tool for tests/ edit scripts): now in STATUS; result checked by the auditor (0a91ac2b
  touches only tests/ and reports).
- m7 concurrent test-engineers / mixed records (output 7, runloop 6, kelpstep 8): none is gate evidence; process lesson:
  an agent stopped at its turn limit can resume when its background job ends (D-263 assumption wrong).
- Notes (10): see audit; no action beyond the above.

## What Phase 5X delivered
v1.81 Wc contract (WC / WD / PX / TF / CL1-CL5, D-254..D-261, D-265); P5c gates; fixw fixtures F-C2, F-W2, F-B2, F-G2
rebuilt on the laptop (P5X-O1b) and frozen (D-262); WD2 refusal of uncorrected W (P5X-I3); test switch (P5X-T7); merge
f323902c; oracle env on the laptop (D-264).

## Costs (this session)
P5X-T7 attempt 2: 397,804 tokens (first agent 261,120; T7c1 95,585; T7c2 41,099). P5X-T8 architect 87,353. Earlier 5X
task costs: in each task report's Cost line. Auditor P5X-AUDIT: 358,153 tokens, 93 tool uses, 749 s.

## Roadmap items added
PL-6 (home path in golden; to widen per M1), PL-7 (oracle/p5x scripts assert old PARITY), PL-8 (scan literal-only).

## Recommendation
Accept Phase 5X as PASS-WITH-ISSUES; tag gate-P5X at f323902c (not pushed); settle M1 before any desktop run; then
Phase 6 planning.
