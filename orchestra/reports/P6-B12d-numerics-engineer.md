# P6-B12d numerics-engineer report: state 0 for already-dead larvae on the GPU (BS6 (4), M1)
Brief: briefs/P6-B12d-numerics-engineer-dead-state.md · Saved by the conductor (condensed). Branch
worktree-agent-a91af3e96e76f7f6a, commit b0be857a (on a3e11bb6 = main 7bc1986f + 3dcfe63c). NOT MERGED.

## Built (1 file, reviewed by the conductor against BS6 (4))
- gpu/cuda/bio/_biodev.py, `_kelp_bio_kernel`: a slot already DEAD when the kernel starts gets `state` 0 if it is PENDING
  or ACTIVE and `write_state` is set, then the kernel returns: no B, no death record, no capture entry. The step kernel
  and the biology kernel's argument list are unchanged.

## Results (checked by the conductor in the results files)
| Run | Result | Results id |
|---|---|---|
| gpu -k "g43 or g41" | 160/160 | gpu/0000000094 |
| biogpu -k "g65 or g610" | 44/56 | biogpu/0000000093 |

The 12 failures: 1 combined (B4 placeholder) and 3 g65_kernel run tests (empty lists, test errors, P6-T2k), all in the
P6-B12b report; 2 migration (sun table, B3) and 6 random walk (Kz, B4), code that is not built yet.

## OPEN: the new branch has not been verified on a GPU
The agent knows of no passing test in these runs that reaches the new branch. It ran only a host check of the kernel's
Python source on NumPy arrays (not a test result). ACCEPTANCE CONDITION for the 1+2 merge: P6-T2k's "State after a death"
test passes on the combined code, with at least one DEAD larva and `state` equal on CPU and GPU.

## Questions, answered by the conductor (brief errors, no contract content)
- Q1: the brief asked for a GPU scratch script, the agent rules forbid GPU code outside check.py. The stricter rule
  applies; the agent was right not to run it. T2k's test takes its place.
- Q2: the 8 unlisted B3 / B4 failures are expected; the brief's selection was wider than the B12b list.

## Guard check (conductor, from the agent's log)
No refusals.

## Deviations
- First commit had a co-author trailer; amended (unpushed, before any test ran).
- Several Bash calls chained commands, against the brief.

Cost: 84,690 tokens, 27 tool uses, 9,786.9 s (agent usage; most of it waiting for the test lock).
