# P4-B2a step kernel + parity API — numerics-engineer (opus) — STOPPED at the turn limit, no report

Brief: orchestra/briefs/P4-B2a-numerics-step-kernel-parity.md. Branch worktree-agent-ae419400a1d75e883, head
ff4bf0c9 (5 commits: skeleton 2696681c, kernels b1db0b48, probes d0c3f2a7, per_step a49a29a9, scan imports ff4bf0c9).
Cost: 262,016 tokens, 111 tool uses, 2,610 s (opus).

## What it left (conductor inspection)
In the gpu cuda package:
- _step.py (262 lines, all 29 names; B2b / B2c names raise NotImplementedError);
- _kernels.py (1213), _parity.py (199), _probes.py (121);
- _rn.py, _mathfn.py, _ledger.py.

gpu suite seq 34 (clean ff4bf0c9):
| File | Result |
|---|---|
| per_step | 24/24 |
| find_elements | 5/5 |
| reference | 6/6 |
| parity_api | 12/16 (fk2 -> B2c, rg1 x3 -> B2b) |
| clock_scan | 6/6 |
| plan | 19/22 |
| math_probes | 0/6 (pass 6/6 when run alone) |

Conductor single-file runs on ff4bf0c9:
- bio_hook, time_blend, launch_shape: NotImplementedError P4-B2c;
- ptx_scan rg3_rg7: no RNG kernel (B2b);
- ptx_scan fk11_4 fastmath self-test: reports nothing (B2a defect);
- source_scan hd3: "DID NOT RAISE Warning" (B2a item).

## Follow-up
P4-B2a2 (D-131): the three B2a items, and the report.
