# P5-I1d finish P5-I1: source through validate_field_data — integration-engineer (sonnet, high) — DONE
Brief: briefs/P5-I1d-integration-source-fillna.md · Branch worktree-agent-af0310732f87a4953 @ 7214f297 (fast-forward of
P5-I1c 31fecbf6; main already merged) · Merged as P5-I1 (see STATUS)
Cost: 36,672 tokens, 45 tool uses, 3,161 s (from the agent's returned usage)

## Change
src/parcels/_core/model.py validate_field_data: reads each data variable's encoding["source"] before `ds.fillna(0)`
and sets it again after (fillna unchanged; metadata only; D-185). xgrid.py unchanged (source survives set_coords).

## Scratch check (/home/danliba/oracle-scratch/p5i1d/src_check.py)
F.fieldset_from_files(p2lib.W10): fs.U.grid._ds U, V, W encoding["source"] = the three
~/data/derived/p0/forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_{U,V,W}.nc paths.

## Tests (~/.orchestra-results/, task id P5-I1, commit 7214f297, clean)
| Suite | Result | File |
|---|---|---|
| runloop (full, G3.3b) | 129/129, 2,466 s | runloop/0000000168-20261203T235507002790Z-7214f2979b-worktree-agent-af0310732f87a4953.json |
| stream --gpu -k "g53 or gb8 or g42b" | 92/92 (81 deselected), 755 s | stream/0000000169-20261204T003300584975Z-7214f2979b-worktree-agent-af0310732f87a4953.json |
| bench/test_release_case2.py | 12/12, 7.9 s | console (pytest) |
kelpstep 242/242 and output 85/85 on P5-I1c b75dfffb (brief: not rerun; gates P5a reruns all suites).
The agent could not find the results paths (check.py printed none); conductor located them.

## Attempts
1 run, 0 failing.

## Refusals / contract issues
None.
