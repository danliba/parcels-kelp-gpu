# P6-B12b integration-engineer report: biology run path, I/O, plan, checkpoint (attempt 2)
Brief: briefs/P6-B12b-integration-engineer-bio-run-path.md · Saved by the conductor (condensed). Branch
worktree-agent-ad8e6d71a436bcb09, commit 3dcfe63c (on c7660dc0 = main 7d8926b2 + 2632096d). NOT MERGED: open questions
below. IF12 diff applied uncommitted, as briefed. Branch check: 9 files, 0 outside engineering paths.

## Built
- kelp/run/_run.py: [biology] config, WB1 parity refusal, DEAD 5, read_tsw widening, temperature-file checks, setup /
  resume / release, CPU and GPU step, the bio_nan_t_steps INFO line.
- kelp/io/_io.py: bio__ checkpoint members. _core/particlefile.py: output columns and metadata.
- gpu/device/_device.py: plan_device_memory(biology=), allocations, ring temp, staging, bio_hook.

## Results (checked by the conductor in the results files)
| Run | Result | Results id |
|---|---|---|
| bio, brief list | 162/167 | bio/0000000080 |
| biogpu, brief list | 39/43 | biogpu/0000000086 |
| gpu, full | 272/274 | gpu/0000000088 |
| gpu, g45_launch_time rerun | 13/13 | gpu/0000000089 |

G6.10 biology-off identity passes on CPU and GPU.

## Failures and the conductor's check
| Tests | Cause | Check |
|---|---|---|
| g43_ptx_scan (1) | old test on this branch | solved on main by P6-T2i |
| g65 combined (1) | B4 placeholder kz_substeps | expected until B4 |
| g66_config BC2 (2) | stock-path refusal missing; needs particleset.py | confirmed; contract BC2 / D-273 M6 decided -> P6-B12c |
| g66_output BO3 (2), g61 TS4 dry ring (1) | tests expect kelp_status 1 on the t = 0 row; the code writes 4 | confirmed: O3 / O4 and the frozen G3.2a test say (4, 0) at the initial write; BO3 says "O4 unchanged". Test error |
| g65_kernel run tests (3) | `_table()` writes empty lists that BC3 refuses | confirmed: the bio suite's own bio_table() omits them. Test error |
| g65_kernel columns (1 of these 3) | also needs OUTSIDE larvae at step 72; per the agent the W10 set has none | premise fails; not re-run by the conductor |
| g45 LT1 (1) | one 0.616 s _soa_gather_kernel transfer (limit 0.5 s), biology off | passed on rerun; cause unknown |

Per the agent's scratch diagnostics (not test results), the BO3 / TS4 bodies hold once the t = 0 status is relabelled, and
the first two g65_kernel tests hold without the empty lists.

## Questions
- Q1 `state` of a dead larva: -1 on the GPU, 0 on the CPU, in every step after the death. Confirmed in code: the step
  kernel's _derive_state has no (DEAD, DEAD) row, and the biology kernel re-derives state only for slots where B ran
  (BS6 (4)). BS5 maps (DEAD -> DEAD) to 0. BS6 (4)'s wording does not cover it: contract gap -> human.
- Q2 particleset.py for BC2 -> P6-B12c.
- Q3 Kc > 0 raises NotImplementedError until B4. Q4 biology launches not in LaunchStats (known).
- Q5 temperature_file is not in the checkpoint's forcing identity (AC12 lists U, V, T, S, W, w_file): a resume with a
  changed file of equal shape and time axis is accepted. -> human.
- Q6 names bio_<table> in static_bytes; "kz" tracer refused without biology. Q7 biology transfers with a slot subset
  copy whole columns (performance).

Deviations: heredoc and `sed -i` on its own scratchpad scripts. No guard refusals.

Cost: 125,273 tokens, 117 tool uses, 3,756.2 s (agent usage).
