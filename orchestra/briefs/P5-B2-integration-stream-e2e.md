# P5-B2 — integration-engineer (sonnet, high) — G5.1 ring / wrap end to end, G5.4, G5.7; P gates at the head

**Why.** MERGE_SPEC v1.78 P5-B2 (orchestra/contracts/MERGE_SPEC.md l. 3962-3963): after P5-I1 (425a16e1) and P5-B1
(cc9d588d) are merged. gates P5a on cc9d588d: all P gates PASS (/home/danliba/.orchestra-results/gates-P5a-cc9d588d99.json;
stream 159 passed, 14 skipped: the G5.7 tests skip because fixture F-B is absent (P5-O1b blocked on a permission the
human lifts), and test_g54_looped_run::test_device_wide_the_33_daily_samples_exist_and_ac7_2_is_reported skipped in
that full run although it passed in the g54-only run 0000000175 — find out why and report).

**Where.** Your OWN worktree from main. Rules of orchestra/briefs/P5-I1-integration-backend-stream-bench.md and D-180 A
hold (Write/Edit only for code; each command plain, nothing chained, no pipes; Python only via orchestra/bin/run;
check.py runs as its own plain command; never kill processes; a refused command: do not rephrase or split it, stop
and report). Heavy suites one at a time (the check.py locks handle it).

**Goal.**
1. Hook (P5-B1b report): call `parcels.gpu.cuda._kernels.bind_device_module(parcels.gpu.backend._registry.device_module_of(backend))`
   once at K3 (1) where the cuda side is activated (find the activation point in src/parcels/gpu/backend/ and the
   KELP-path run loop; GB5). Result-neutral: G4.2b / P4 G4.1 must still pass.
2. Run `orchestra/bin/run python tests/check.py gates P5` at your branch head first to see which P gates fail
   (G5.1, G5.3, G5.4, G5.7). Fix what the contract asks of the code (G5.1 ring / wrap end to end; G5.4 looped run
   SK3-SK7) in src/ only. G5.7 will skip until F-B exists: do not try to build or fake F-B; make sure the GPU side
   G5.7 needs (BC11 run path, `kelp_element_lookup`) works — the conductor reruns G5.7 when F-B is in place.
3. Then at your head: `check.py gates P5a`, `gates P5`, `gates P4a`, `gates P4` (one at a time). Report each line.

**Files you may write.** src/parcels/** (the run path, backend, gpu/device, gpu/cuda as needed); bench/ only if a
test path needs it; scratch /home/danliba/oracle-scratch/p5b2/. Not tests/, contracts, golden data, orchestra/bin.
**Contract sections.** v1.67-v1.78 Phase 5 rows: RT1-RT7, FW1-FW7, RW1-RW4, SK3-SK7, BC9, BC11, GB1-GB8, K3, AC1-AC12.
**Tests that must pass.** gates P5a, P4a, P4 all P gates PASS; gates P5: G5.1, G5.3, G5.4 PASS; G5.7 skip only (F-B).
**Attempt budget.** 5 failing runs per signature (task id P5-B2). **Dependencies.** P5-I1, P5-B1 merged (cc9d588d).
**Out of scope.** performance changes (P5-B3), tolerance or test edits (a test you think is wrong: report it),
F-B, the comparison fork.
**Report.** Final message = section 8 report (branch, commits, each gates line with its results file, the AC7.2
skip explanation, refusals). Saved as orchestra/reports/P5-B2-integration-engineer.md. Write the report as soon as
the last gates run returns (turn limit 80); if near the limit, stop and report what is left.
