# P4-T1a — architect — Phase 4 contract rows, part A (DRAFT; saved by the conductor)

Session 1 hit maxTurns 120 without a report (178,681 tokens, 159 tool uses, 1939 s). Its work was kept. The resume
session (180,457 tokens, 45 tool uses, 563 s) wrote the missing stubs and this report (its final message, condensed).
Cost: 359,138 tokens in total.

## Rows (MERGE_SPEC.md, line numbers at the resume)
- Status paragraph: lines 38-45.
- Change log: 271-301.
- D-054 clarifications:
  - v1.24 K3 last sentence (A1-4, 1283): a later execute starts at the run clock;
  - v1.37 MP1 (1728): "Heavy now" names runloop and output.
- v1.45 PA1 (2070): amended under D-101. Removing parallel=True from a listed function must fail.
- "## Contract v1 (Phase 4 rows)" at 2079:

| Section | Line | Rows |
|---|---|---|
| v1.46 OPEN-49..61 | 2126 | — |
| v1.47 device module and host/device boundary | 2148 | DM1-DM6, HD1-HD4 |
| v1.48 fused kernel | 2181 | FK1-FK12 (+ G4.3 proposals) |
| v1.49 device SoA | 2213 | DS1-DS7 |
| v1.50 record transfer and prefetch | 2249 | RT1-RT10 |
| v1.51 memory and auto-sizing, 10 M report | 2277 | AS1-AS6 |
| v1.52 RNG on device | 2302 | RG1-RG7 |
| v1.53 context and locks | 2325 | CX1-CX6 |
| v1.54 restart across devices | 2340 | RD1-RD6 |
| v1.55 clocks, startup, comparison fork | 2364 | TM1-TM4, SU1-SU3, WF1-WF3 |
| v1.56 carried items | 2382 | — |
| Part-B marker | 2400 | — |

- Dated pointers, with no rule changed: v1.17, v1.19, v1.27 rule 1, v1.33 SL5, v1.34 CK12.
- D-099 (pending) in DECISIONS, with an addendum by the resume (stubs; OPEN-59/60).

## OPEN items (recommendation)

| Item | Question | Options and recommendation |
|---|---|---|
| OPEN-49 | B1/B2 vs the 10 M / 150 B inputs | (a) coexist: G4.4 unchanged, 10 M as a separate R report G4.7. Recommended (a). |
| OPEN-50 | GPU selection | (a) env PARCELS_KELP_DEVICE, default cpu / (b) TOML / (c) kernel name / (d) auto. Recommended (a). |
| OPEN-51 | FMA off | (a) explicit dmul_rn / dadd_rn / ddiv_rn / dsqrt_rn helpers + fastmath=False, lto=False. Recommended (a). |
| OPEN-52 | M2 PTX test vs inline libdevice fma | (a) scan a "twin" build with external transcendental declarations. Recommended (a); it amends M2 test idea (2). |
| OPEN-53 | W on the device | (a) float64, computed on the device, 117.5 MB/record (amends B3's number). Recommended (a). |
| OPEN-54 | Host/device position sync | (a) on demand, per step only if user kernels run. Recommended (a). |
| OPEN-55 | G4.4 measure | (a) the fork's allocation ledger is gated, device-wide usage reported. Recommended (a). |
| OPEN-56 | GPU restart | (a) GPU->GPU bitwise in G4.2, CPU->GPU in G4.1, GPU->CPU reported, plus a `build` key in the checkpoint. Recommended (a). |
| OPEN-57 | Resume cross-checks | (a) CK11 step (1b), five checks. Recommended (a). |
| OPEN-58 | Evidence ordering | (a) a `seq` field / (b) monotonic_ns / (c) clock fix only. Recommended (a). |
| OPEN-59 | — | DECIDED (a), D-101 (removal reported; a new P4a test file). |
| OPEN-60 | — | DECIDED (a), human input 9: profile before any GPU BUILD task is spawned. |
| OPEN-61 | Mesh persistence | (a) not in Phase 4. Recommended (a). |

## Stubs (pure Python; no numba / numba.cuda at import)
- src/parcels/gpu/cuda/interfaces.py: 27 names (step 5, W 3, RNG 3, run API 10, measurement 6), binding
  parcels.gpu.cuda._step.
- src/parcels/gpu/device/interfaces.py: 7 names, binding parcels.gpu.device._device.
- src/parcels/gpu/rng/interfaces.py: 3 names, binding parcels.gpu.rng._cpu.
- Eight "stub readings" are marked in the docstrings, for part B to confirm or amend:
  1. launch-list upload in soa_to_device;
  2. allocate_record_slots returns (slots, w_staging);
  3. DeviceRecordSlot temp / salt room;
  4. device_step keywords;
  5. "report_" probe keys;
  6. resolve_device makes no CUDA call;
  7. plan_device_memory inputs;
  8. PrefetchStats field names.

## For part B (beyond the marker and addenda A-D)
- AS4's ledger allocation function has no public name.
- TM2 needs the dispatcher overload count (KernelInfo has only py_func).
- The ledger peak is per process and not resettable: run G4.4 in its own process, or add a reset.
- FK12 cites "v1.50 RT2" where RT1 is meant (text).
- Confirm or amend the eight stub readings.
- Addendum A: choose the test file (a new P4a file per OPEN-59 (a) is accepted by the conductor).

## Conductor checks
- All three stubs and `parcels` import, and numba.cuda is not loaded.
- AST: every public stub function body is a docstring + raise NotImplementedError. The only exceptions are the nested
  params/fields helpers of the binding block, the same pattern as step/interfaces.py.
- gates.yaml, tolerances.yaml and tests are unchanged.
- The draft stays uncommitted until checkpoint 1, as in Phase 3.
