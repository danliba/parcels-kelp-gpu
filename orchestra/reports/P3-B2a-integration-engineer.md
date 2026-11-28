# P3-B2a slots, releases, output, run-setup rows — integration-engineer (sonnet, medium)
Brief: briefs/P3-B2a-integration-runloop-output.md · Worktree branch: worktree-agent-a70156fabb77ff32e · Commits: ac473daa
Cost: 272,670 tokens, 64 tool uses, 3170 s.
## Result
PASS for this task's scope. Three failures remain:
- one test defect (D-093);
- two O13 tests that need write_checkpoint (P3-B2b).
## What changed
- src/parcels/kelp/io/_io.py (new): all 15 names. The checkpoint functions raise NotImplementedError until P3-B2b.
  parcels_fork_commit is cached and runs git on the checkout of the imported src/.
- src/parcels/kelp/run/_run.py:
  - K3: R30, SL5 capacity, the release queue ordered by (release_step, id) with float64 release values, the id→slot map, next_id and L;
  - the release write before activation, with the lazy sweep;
  - the SL5 refusal happens before any slot changes;
  - SL12;
  - kelp_prepare: K3, the dt check, O12, O6 (2), and window and whole-step checks. pset._kelp is set only after every check passes;
  - kelp_enqueue_added (SL6);
  - AU4 counter, AU6 W-file times, AU7 element cells only, AU8 message;
  - single-record fieldset origin.
- src/parcels/_core/particleset.py: SL6 add (high-water mark, grid/clock validation, atomic refusal); execute calls
  kelp_prepare before the initial write; StopAll ends the execute.
- src/parcels/_core/particlefile.py: on a KELP-path set, kelp_status/failure_reason int8 columns with O9 metadata, and the
  OUTPUT_METADATA_KEYS. The stock path is unchanged.
## Tests (engineer's runs)
- conversion: 183/183.
- wfield: 84/84.
- kelpstep: 174/174.
- output test_g32a: 40/42 (O13 i/ii need write_checkpoint).
- runloop G3.1: all pass except test_g31_step_grid::test_record_times_with_spacing_86401_refused_for_dt_above_1[7.0].
  - 86401 = 7·12343, so for dt 7 only Δ_0 = 86400 offends, and the message correctly names Δ_0.
  - The test asserts "86401", so this is a test defect (D-093).
## Attempts
Within budget (1 of 5 for the step_grid signature).
## Contract issues
none
## Out of scope, noticed
- Design choice, for the audit: on a set that has run, execute takes start_time from the run clock (stock uses min(t), which can
  be a queued release time). The two are identical whenever a particle is ACTIVE.
- Memory warnings: conversion 3470 MB and wfield 4968 MB, both above the 1500 MB non-heavy limit (a gates.yaml `suites` flag matter).
- Heavy runs waited about 7 min on the lock while P3-B1 ran.
