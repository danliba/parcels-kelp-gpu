# P4-T4g fold in OPEN-69..74 (D-126) — architect

Brief: orchestra/briefs/P4-T4g-architect-open69-74.md. Main checkout, HEAD 1362eb84 plus the P4-T4f draft. Nothing
committed by the agent.
Cost: 211,337 tokens, 86 tool uses, 495 s.

## Result
PASS. All six decisions of D-126 are in the contract, and the reader-hook stub is added (D-127).

## Reader hook
`read_record_host(ds, record: int, mesh: ConvertedMesh, config: KelpRunConfig, staging: Mapping[str, ndarray]) -> None`
- **Patch point:** `parcels.gpu.device._device.read_record_host`, looked up at every read.
- **Calls:** every forcing read of a GPU run goes through it, on `parcels-kelp-prefetch`, positionally.
- **Error message:** a hook failure is re-raised on the main thread with `record <index>` in the message.

## Changes
- **MERGE_SPEC:**
  - status sentence and change log;
  - v1.47 device row (11 names; it also adds LaunchStats, kelp_launch_stats and season_capacity, which were missing);
  - DS7, RT4 (i)-(v), RT6, the prefetch_determinism proposal row;
  - AS4 (2), RG3, RG7 pointer;
  - OPEN-69..74 marked decided;
  - RR4 (36 + 72 = 108 steps), BH7.
- **tolerances.yaml:** the P4.G4.2 prefetch_determinism quantity and horizon text, plus comments. No value changed.
- **src/parcels/gpu/device/interfaces.py:** the `read_record_host` stub and its `_CONTRACT_NAMES` entry (11 names).
- **src/parcels/gpu/cuda/interfaces.py:** `KernelInfo.py_func` docstring (D-125 (a)).
- **DECISIONS:** D-127.

## Conductor checks (all pass)
- The parsed YAML diff is only prefetch_determinism horizon / quantity (str -> str).
- The device stub AST adds only `read_record_host`; the cuda stub AST is unchanged.
- The import does not load numba.cuda.
- The stub raises NotImplementedError, and the signature is as above.

## Out of scope, noticed
- **RR4 delayed run, timing:** record 2 is late only if steps 0-71 take less than about 2 s of wall time. This is
  likely at 10k particles, but not guaranteed. The test of the test fails loudly if it does not hold. Watch in
  P4-B3.
- **v1.66 test map:** the cell for gpu/test_g42_prefetch.py does not name `read_record_host` (text only, later pass).
