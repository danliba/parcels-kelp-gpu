# P5-I1c AC12 write-time WARNING; source through from_sgrid_conventions — integration-engineer (sonnet, high) — PARTIAL
Brief: briefs/P5-I1c-integration-ac12-warning.md · Branch worktree-agent-a93a2f3e40192dece @ 31fecbf6 (b75dfffb code;
a3328661 merge of main 8e7f2fef; 31fecbf6 WARNING wording) · Not merged
Cost: 83,544 tokens, 80 tool uses, 6,550 s (hit the 80-turn limit; report saved by the conductor from its hand-back)

## Result
PARTIAL: code done; kelpstep and output pass; runloop (full) was still running at hand-back; stream and bench not run.

## Changes (Edit only)
1. src/parcels/_core/model.py `preprocess_sgrid_model_data` (called by StructuredModelData.from_sgrid_conventions):
   its transpose / expand_dims dropped each variable's encoding; encoding["source"] is now saved before and restored
   after (metadata only; D-185). Not inspected directly by the agent; evidence is the g33b run.
2. src/parcels/kelp/io/_io.py `warn_unsourced_forcing(ds, config)`, called in write_checkpoint before
   forcing_identity_meta: for each of U, V, T, S, W present without a non-empty encoding["source"], one WARNING on the
   `parcels` logger: "KELP checkpoint: no forcing identity for field <name> (no source file in its encoding); a resume
   cannot check this field's file". forcing_paths unchanged (already matched AC12 (i)-(iii)).

## Tests (~/.orchestra-results/, task id P5-I1)
| Suite | Result | Commit |
|---|---|---|
| kelpstep | 242/242, 971 s | b75dfffb |
| output | 85/85, 1043 s (33 min lock wait) | b75dfffb |
| runloop (full, G3.3b) | 117/129 (12 g33b: no key forcing; source lost in validate_field_data, conductor trace) runloop/0000000167-20261203T231027958253Z-31fecbf636-worktree-agent-a93a2f3e40192dece.json | 31fecbf6 |
| stream --gpu -k "g53 or gb8 or g42b" | not run | — |
| bench/test_release_case2.py | not run | — |
31fecbf6 touches only the warning helper after the kelpstep / output runs.

## Attempts
0 of 5 failing runs.

## Refusals / contract issues
None.
