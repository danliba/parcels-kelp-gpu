# P5X-I2 — integration-engineer: case2 --setup-split and --load-log

Cost: 144,434 tokens, 67 tool uses, 587 s.
Branch p5x-i2-setup-split, commit b13e3ce5 (from main 4298c698). Merged into main at 3e12bbcf (conductor).
Merge checks:
- verify_manifests branch: 3 files, 0 outside engineering paths;
- check: manifests OK, before and after the merge;
- `orchestra/bin/run python -m pytest bench -q` on the merged result: 118 passed.

## Result
- `--setup-split` (gpu and cpu builds) splits the host time from the worker's start to the first step into four
  buckets: numba_compile, cuda_context, field_setup and other.
  - `numba_compile` has a per-dispatcher table with cache hits / misses taken from `stats` deltas, the self time per
    compile, a cross-check against the final `stats`, and a snapshot diff of the .nbi / .nbc files.
  - The NUMBA_CACHE_DIR info is recorded.
- `--load-log` (any build) runs a driver-side 1 s `/proc` sampler. It writes `load.jsonl` and adds a `load` summary to
  the JSON: other-process CPU, the top offenders, loadavg and MemAvailable. The sampler costs about 0.2 % of one core.
- With both flags off nothing changes. Two-checkout runs work through `--src-repo`.
- `--setup-split` exits 2 with kelp / wyatt / stock and with `--profile`.

## Wrapped functions
- **numba_compile:** `Dispatcher.compile` (CPU); `CUDADispatcher.compile` and `compile_device` (gpu). They are wrapped
  at class level before `import parcels`.
- **cuda_context:** `_Runtime._get_or_create_context_uncached` and `_activate_context_for`; the first call counts.
- **field_setup:**
  - in `_run`: `_resolve_setup_config`, `_converted_and_step_mesh`, `_check_mesh`, `_record_times`, `_check_w_file`,
    `_build_record`, `_build_gpu`, `_finish_gpu`;
  - `convert_mesh`;
  - in `_device`: `plan_device_memory`, `read_record_host`, `_GpuSet.upload_setup`, `prepare_step`, `h2d`;
  - `allocate_device_soa`, `allocate_record_slots`, `build_step_mesh`;
  - the driver's `_fieldset()` span.
- **Accounting:** priority numba_compile > cuda_context > field_setup > other, so a compile inside a field call is
  taken out of field_setup. The strict outermost-wins value is kept as `field_setup_outermost_incl_s`.

## Limits (agent)
- `compile_device` has no cache counters.
- A cached kernel's cubin load and link at first launch is outside `compile`; it lands in other or field_setup.
- numba-cuda fires no `numba:compile` event for kernels, so the CUDA evidence is the `stats` delta plus the cache files.
- Only the main thread is bucketed.
- Not exercised on a GPU.

## Invocation (two checkouts, both flags; perf-runner)
From the src checkout, `/home/danliba/bench-runs/gates-eebdf70c`:

```
orchestra/bin/run python /home/danliba/parcels-gpu/bench/case2.py run --setup-split --load-log \
  --src-repo /home/danliba/bench-runs/gates-eebdf70c --build gpu --layout a --n 100000 \
  --release-file F --out-dir O --json-dir J
```

Use `--build cpu` for the CPU run.
