# P5-T4m G4.2d context fix — test-engineer (sonnet, medium)
Brief: briefs/P5-T4m-test-engineer-g42d-context-fix.md · main checkout · Commits: none
Cost: 71,715 tokens, 36 tool uses, 983 s (from the agent's returned usage)
## Result
STOPPED (refused command), not fixed.
## Findings
Repro: `-k "g42b or g42d or g43a"` 12 failed (10 G4.2d stated mode + 2 g43a cuda.jit tests CONTEXT_IS_DESTROYED via
Context.prepare_for_use); `g42b or g43a` 18/18; `g42d or g43a`, `g42d or g51_ring` pass. Results stream/0000000238-242.
Hypothesis (unproven): g42b's day10() closes the context; normally g43a's ledger test revives it via
parcels.gpu.cuda._context.ensure_live_context(); repeated S.release_parent_context() calls in g42d (double close of an
idle primary context, cuDevicePrimaryCtxRelease INVALID_CONTEXT in the control log) leave a state the repair refuses.
First fix (context_is_live guard in _streamlib.release_parent_context): no effect (0000000241).
## Refusal (recorded)
A temporary debug fixture in tests/contract/stream/conftest.py logging context state to a scratchpad file, then the
-k run: refused by the permission classifier ("Undermining Oversight"). Fixture removed (conftest unchanged). Not retried;
the conductor does not approve instrumentation in another form.
## Attempts
28e8b36c10e7 2/5.
