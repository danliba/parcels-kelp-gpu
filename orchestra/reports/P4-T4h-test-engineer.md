# P4-T4h prefetch tests use the named reader hook (OPEN-70 / 71 (a)); re-freeze — test-engineer

Brief: orchestra/briefs/P4-T4h-test-engineer-reader-hook.md. Main checkout. Nothing committed by the agent.
Cost: 33,688 tokens, 15 tool uses, 79 s.

## Result
PASS. test_g42_prefetch.py: 10/10 fail as "stub", all NotImplementedError from `resolve_device`. No assert, code or
other failures. The ids are unchanged, so freeze-ids was not run. Re-frozen 142 files, manifests OK.
tests/MANIFEST.sha256 sha256 0d6b5279bec12a480bb7d58bb7d7cd143a876d551881d01b492a76d22992c4c7.

## Changes
- **_g42lib.py `reader_hook(delay_s=0.0, fail_at_record=None)`:**
  - It calls `resolve_device({DEVICE_ENV: "cuda"})` first, then imports `parcels.gpu.device._device` inside the
    context manager.
  - It wraps `_device.read_record_host`. The record comes from `args[1]` or from the `record` keyword.
  - It sleeps `delay_s` on every read. At `fail_at_record` it raises RuntimeError("planted reader failure").
  - It yields calls / records / threads, and restores the attribute in `finally`.
  - The xarray `get_duck_array` patch is removed.
- **test_g42_prefetch.py::test_rt4_a_reader_exception_...:**
  - It uses SEGMENTS (36 + 72 steps) with fail_at_record=3 and asserts "record 3" in the message.
  - The plain `resolve_device` call stays before `pytest.raises`, so a stub failure is not swallowed.
  - The docstring is updated. The [delayed] run needed no change.

## Runs
2 single-file runs, under the gpu lock.

## Notes
- The guard rejected 2 commands that combined a Python heredoc with an orchestra/bin path. Neither ran. This is the
  known v0.4 item 8 pattern.
