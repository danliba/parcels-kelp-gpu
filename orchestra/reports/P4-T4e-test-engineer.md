# P4-T4e gpu G4.4 + G4.5 files, final stub-failures, final freeze — test-engineer

Brief: orchestra/briefs/P4-T4e-test-engineer-gpu-g44-g45.md (re-dispatched unchanged on 2026-11-29; the first dispatch
never ran).
Cost: 172,903 tokens, 53 tool uses, 858 s (sonnet, medium).
Commits: none by the agent (the conductor commits).
Conductor check:
- verify_manifests check: OK.
- tests/MANIFEST.sha256 has 142 lines, sha256 059210ef...b177b.
- gpu.json holds 263 ids.
- The seq 17 JSON gives stub 246, assert 0, code 0, other 0, 17 passed on stubs.

## Result
PASS. The final `check.py stub-failures gpu` run is seq 17: **263 tests, stub 246, assert 0, code 0, other 0, 17 pass on
stubs**. Those 17 are the same ones already explained in P4-T4c and P4-T4d (D-123 (3)). Re-frozen: **142 files**.

## New files (69 tests)
| File | Tests | Rows covered |
|---|---|---|
| tests/contract/gpu/test_g44_vram.py | 8 | AS4 (2), AS5, GS1, GS2. Reads the GS1 child through the conftest's `gs1_result`. |
| tests/contract/gpu/test_g44_soa.py | 13 | DS1, DS6, AS4 (1), PB1, CX5. Synthetic. |
| tests/contract/gpu/test_g44_plan.py | 22 | AS1-AS3, DS7, BH6, BH7, CS1-CS3. Dry plans, plus one small GPU set and one GS1 read. |
| tests/contract/gpu/test_g45_launch_time.py | 13 | LT1, LT2, TM2, TM3, PB2, PB5 |
| tests/contract/gpu/test_g45_jit.py | 7 | SU1-SU3, TM2. Cold and warm children. |
| tests/contract/gpu/test_g45_clock_scan.py | 6 | TM1, LT3 |

- **New helpers:** `_g44lib.py`, `_g45lib.py` and `scripts/gpu_g45_jit_child.py`.
- **Edited frozen helper (D-124):** `_gs1_child.py` now also writes `pid`, `nvidia_smi_used_mib_before_context`,
  `device_wide_baseline` (sampled after context creation) and `device_wide_min_free_sampled`.
  - The `device_wide` tolerance needs a baseline and a peak, and the old JSON had neither.
  - It adds a daemon sampler thread that reads cuMemGetInfo every 0.25 s (a pacing wait, not a duration measurement).
- **Tolerances:** read from tolerances.yaml `P4.G4.4` / `P4.G4.5` via `G.tol(entry, gate)`, never typed in.
- **Expected ids:** `expected_ids/gpu.json` went from 194 to 263 ids (`check.py freeze-ids gpu`).
- **Unchanged:** the G4.1-G4.3 files, check.py, src/ and the contracts.

## Stub-failure table (whole gpu suite, seq 17)
| File group | Result on stubs |
|---|---|
| G4.1, G4.2, G4.3 files (unchanged) | stub, except the 17 known passes below |
| test_g44_vram | 8 stub |
| test_g44_soa | 13 stub |
| test_g44_plan | 22 stub |
| test_g45_launch_time | 13 stub |
| test_g45_jit | 7 stub |
| test_g45_clock_scan | 6 stub |

## Explanations
- **assert / code failures:** none.
- **Passes on main:** only the 17 known ones, all from G4.1 files. No new test passes on stubs.
  - test_g41_parity_api: 11 signature checks.
  - test_g41_reference: 6 fixture and CR7 scan checks.
- **How the new tests reach "stub" and not "assert":**
  - Each test calls a contract function before its first assertion.
  - Tests that only read the GS1 child's JSON, or start the JIT children, call `require_build()` first. That is
    `resolve_device({"PARCELS_KELP_DEVICE": "cuda"})`, a stub with no CUDA call.
  - The clock-scan tests call `device_kernels()` first, as the G4.3 scans do.
- **Clock scanner on the real tree:** it was exercised outside pytest. It finds 0 findings in the 23 files under
  src/parcels/gpu, src/parcels/kelp and bench, and it reports all the planted forms.

## Runs
- Full gpu run: 1 (seq 17).
- Single-file runs with the lock command: 4 (test_g44_vram, test_g44_plan, test_g44_soa, test_g45_launch_time), all
  stub.
- test_g45_jit and test_g45_clock_scan were confirmed only by the final full run.
- Collect-only checks: 6.

## Results files
- Final run: `/home/danliba/.orchestra-results/gpu/0000000017-20261129T184650256602Z-2cc896260a-dirty-main.json`.
- Single-file runs: in the conductor session scratchpad (`vram.json`, `plan.json`, `soa.json`, `lt.json`).

## Contract questions (for the architect, P4-T4f)
1. **Unnamed hooks for plan monkeypatches (DS7, BH7).** The "extra 100 B column" and "biology reservation 26 B" tests
   have no contract hook.
   - The tests patch a module-level dict (found by its keys) in `parcels.gpu.device._device`, or an int constant named
     `*BIOLOGY*` equal to 24.
   - Please name the hook or the table.
2. **CS1 with dt < 0.** Assumed: release times of `-k * 86400` with dt = -1200 give the same capacity (375). Please
   confirm.
3. **AS3 INFO line.** The test requires the substrings `capacity=`, `source=`, `depth=`, `total=`, `budget=`,
   `per_slot=`. It does not check the exact formatting of `per_slot=`.
4. **Kernel family names (LT1).** The contract names no kernel other than `_kelp_step_kernel`.
   - The test requires at least 2 other kernels and one name containing "gather" or "scatter".
5. **AS4 (2) peak.** "Per step boundary" sampling is not observable from outside, so the child samples with a thread.
   A contract accessor for device-wide samples would be cleaner.
6. **WSL cuMemGetInfo.** `device_wide` asserts only that samples exist, plus that the nvidia-smi baseline exists if
   the tool does.

## Not done
- SU1's CPU-build cold/warm pair, and SU3's setup-split fields. These have no accessor and belong to G4.6.
- No test calls `kelp_device_plan` or `device_free` with a live context while the GS1 child runs (that would need a
  second context in the parent).
- The GS1 child and the JIT children have never run against a real implementation.

## Freeze
- `verify_manifests.py freeze tests`: **142 files**; check OK.
- tests/MANIFEST.sha256 sha256 `059210ef0131e879b7cdbe0d8ce224650ec4da3187e8c8f504583f0a104b177b`.
- This is the final Phase 4 test freeze before BUILD.
