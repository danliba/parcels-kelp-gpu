# P2-A1 Packed-forcing refusal (P2a G1.1a) — integration-engineer (sonnet, medium)
Brief: briefs/P2-A1-integration-packed-refusal.md · Worktree branch: worktree-agent-a6502ca240cd13ffa · Commits: 187f02ac (merge f4e27469)
## Result
PASS — packed-refusal tests pass; conversion 113/161, the 48 failures are exactly test_g11a_tsw_refusal (P2-B2).
## What changed
- src/parcels/kelp/_conversion.py: decode_land refuses non-float dtypes ("packed" + dtype); face_velocities and
  face_velocities_from_sgrid check dtype, scale_factor, add_offset (.attrs and .encoding; non-float encoding dtype) on U
  and V before reading values (no partial result); identity attributes accepted; v1.7 L3 untouched; KELP BSD-3 header.
## Tests
conversion (worktree): 113/161, failures 48 tsw_refusal. Conductor after merge (f4e27469):
~/.orchestra-results/conversion/20261122T122947689982Z-f4e27469fc-dirty-main.json 113/161, all 48 failures in
test_g11a_tsw_refusal.py (checked per id), so P1 87 and packed_refusal pass. dirty = STATUS.md + untracked scratch file.
## Attempts
1 of 5 (signature 02135a6817be = the tsw_refusal set).
## Contract issues
none
## Out of scope, noticed
none
Cost: 24,795 tokens, 5 tool uses, 69 s (sonnet, medium).
