# P4-T4h — test-engineer (sonnet, medium) — OPEN-70 / 71 (a): prefetch tests use the named reader hook; re-freeze

**Goal.** Carry out the test side of D-126 / D-127. The contract and stub are done in P4-T4g:
- the hook is `read_record_host(ds, record, mesh, config, staging) -> None`;
- the patch point is the module attribute `parcels.gpu.device._device.read_record_host`;
- it is called positionally on the thread `parcels-kelp-prefetch`, so the record is `args[1]` / `record`.

Steps:
1. **tests/contract/gpu/_g42lib.py `reader_hook` (:202-226).** Stop patching
   xarray `ImplicitToExplicitIndexingAdapter.get_duck_array`. Instead:
   - wrap the module attribute `parcels.gpu.device._device.read_record_host`;
   - support a delay per record (`delay_s`) and a failure at a given record (`fail_at_record`, the record index);
   - restore the original attribute afterwards.
   Import `parcels.gpu.device._device` inside the context manager, not at module import. On stubs `_device.py` does not
   exist, and the failure must still be classified "stub": call the contract function first (e.g. `require_build()`)
   before the import, as the G4.4 / G4.5 files do.
2. **test_g42_prefetch.py::test_rt4_a_reader_exception_is_raised_on_the_main_thread_naming_a_record (:123).**
   - Plant the failure at record 3.
   - Run past step 72: RR4's two-call protocol (36 + 72 steps) or an equivalent, as amended RT4 (v) says.
   - Assert that execute raises on the main thread with a message containing `record 3`.
   - Keep the test id unless a rename is unavoidable; if it changes, update expected ids.
3. **Check the other users of `reader_hook`** (the [delayed] run at :39, and RT6 / RR4) against amended RT4, RT6, RR4
   and the prefetch_determinism protocol (108 steps, two calls). Change only what the D-127 amendments require.
4. **Run test_g42_prefetch.py once**, with the single-file lock command below. Required: every test fails as "stub"
   (no "assert", "code" or "other"). If ids changed, run `check.py freeze-ids gpu` (it takes the gpu lock).
5. **Re-freeze:** `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze tests`, then `check`.
   The freeze also picks up the P4-T4f/T4g contract edits (MERGE_SPEC.md, tolerances.yaml), which are expected
   mismatches now.

Single-file command:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider tests/contract/gpu/test_g42_prefetch.py`
with ORCHESTRA_GPU_LOCK=held for that command only. Do not run `gates`, and do not run full heavy suites.

**Files to read.**
- orchestra/briefs/_common.md.
- DECISIONS D-123..D-127.
- orchestra/reports/P4-T4d-test-engineer.md.
- MERGE_SPEC RT3, RT4, RT6, RR4 (as amended by P4-T4g).
- tolerances.yaml P4.G4.2 prefetch_determinism.
- src/parcels/gpu/device/interfaces.py (`read_record_host`).
- tests/contract/gpu/_g42lib.py, test_g42_prefetch.py, _g44lib.py (for the require_build pattern).

**Files you may write.**
- tests/contract/gpu/_g42lib.py;
- tests/contract/gpu/test_g42_prefetch.py;
- tests/contract/expected_ids/gpu.json (only if ids change);
- tests/MANIFEST.sha256.

**Tests that must pass.** test_g42_prefetch.py classified all "stub"; verify_manifests check OK.
**Attempt budget.** 5 failing runs per signature; at most 3 single-file runs.
**Dependencies.** main 1362eb84 plus the uncommitted P4-T4f/T4g contract and stub draft (keep it).
**Out of scope.** src/, contracts, check.py, other test files.

**Report.** Your final message is the report (section 8 template). Include:
- the diff summary per file;
- the stub classification of the file;
- the ids (changed or not);
- the frozen file count and the MANIFEST sha256.

Hand it back exactly once, at the end.
