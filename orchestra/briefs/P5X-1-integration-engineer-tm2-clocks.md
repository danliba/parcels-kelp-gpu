# P5X-1 — integration-engineer — TM2 intermittent failure: can CUDA-event time legitimately exceed the host cross-check? (D-230)

**Goal.** Phase 5X item 1 (D-230). G4.5's test
`tests/contract/gpu/test_g45_launch_time.py::test_tm2_event_time_is_not_above_the_host_cross_check_for_every_timed_launch`
fails intermittently: 10 of 35 gpu runs (P4 development 2026-11-29/30, P5-B4 294-296, gate re-run 368 at ae7d48bf).
In 368: 8 `_soa_gather_kernel` launches with event_s above host_s by 0.1-0.7 ms (0.3-1 %), e.g. step 15 event
52.596 ms vs host 52.362 ms. Find out, with evidence, whether CUDA-event time and the host `perf_counter` cross-check can
legitimately disagree by ~1 % on this machine (RTX 2060, WSL2 / WDDM, numba-cuda), and why only (or mostly) the SoA
transfer launches; then PROPOSE a fix (code, test or contract text) with evidence. Do not apply a contract or tolerance
change: those need the human (no tolerance change without approval).

**Read.** orchestra/contracts/MERGE_SPEC.md rows TM1, TM2, TM3, LT1, LT2, PB5, HD2, HD4, FK1; tolerances.yaml
P4.G4.5 launch_time; src/parcels/gpu/device/_device.py (`_record_launch` l. ~666, `_resolve_launches` l. ~673 — note
host_s = perf_counter at RESOLVE time minus t0, not t1 - t0 — `_timed_transfer` l. ~692, the step-kernel launch path);
tests/contract/gpu/test_g45_launch_time.py, tests/contract/gpu/_g45lib.py (`timed`), the GS1 conftest fixture;
orchestra/reports/P5-B4-integration-engineer.md line 77; result JSONs ~/.orchestra-results/gpu/0000000368-*.json and
0000000294-296 (read only).

**Method (suggested, not binding).** (1) Read the code path: what exactly each clock brackets for transfers vs step
kernels (e0 stamped after `e0.synchronize()`, host t0 taken BEFORE `e0.record()`; host end taken at resolve). (2) A
scratch experiment (your own scratchpad, run under the gpu lock with `orchestra/bin/lock.py`, as P4 experiments did;
one GPU job at a time): repeated timed transfers / kernels of GS1-like sizes, recording event vs host intervals with
both t1 - t0 and resolve-time host stamps, to show the distribution of event - host and whether events can exceed a
host interval that brackets them (clock rates, WDDM batching, event resolution ~0.5 us, perf_counter resolution).
(3) If the cause is a measurement-placement defect in src/ (the host bracket does not contain the event pair), propose
the code change; if the clocks legitimately disagree, propose the contract / test wording for the human (no number
changed by you). Show the proposed change reduces failures: e.g. 20 runs of `-k tm2` before/after on your branch.

**Files you may write.** Your branch worktree (isolation): src/parcels/gpu/device/_device.py only if the cause is a
code defect (no interfaces.py, no tests/, no contract); scratch scripts in your scratchpad. Do not merge. Report at
orchestra/reports/P5X-1-integration-engineer.md is saved by the conductor from your final message.

**Contract sections.** TM1-TM3, LT1-LT2, PB5, HD2 (vi), HD4.

**Tests that must pass (if you change src/).** gpu suite on your branch: `orchestra/bin/run python tests/check.py
suite gpu --gpu --task P5X-1` (271/271; TM2 included), plus 20 × `-k tm2` runs reported (pass count before and after).
kelpstep suite unchanged.

**Attempt budget.** 2 fix attempts; 1 investigation pass. Stop and report if the cause cannot be shown.

**Dependencies.** main at or after ae7d48bf (A14 test fix). Runs only after the D-230 gpu re-run has finished (the
conductor spawns you then).

**Out of scope.** Any tolerance or contract edit; test edits (the test-engineer owns tests/); other gates; tuning.

**Rules.** Python only via orchestra/bin/run; GPU work under the gpu lock (orchestra/bin/lock.py gpu) — but do NOT
wrap bench/case2.py, bench/soak.py or bench/profile_g59.py in lock.py; one heavy job at a time; never kill processes you
did not start; a refused command: stop and report, do not rephrase. Final message: section 8 report (Result, What
changed, Tests, Attempts, Contract issues, Out of scope noticed) with the evidence paths.
