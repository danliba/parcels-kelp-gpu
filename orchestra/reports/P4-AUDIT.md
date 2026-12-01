# P4-AUDIT: independent audit of Phase 4 (and P4a)

- Auditor: P4-AUD1 (items 1-5), P4-AUD2 (items 6-10, verdict)
- Phase 4 head: 1c732215 (code / test head for gates P4a / P4: 5d05285c). `git diff --stat 5d05285c..HEAD -- src tests bench
  tools orchestra/contracts orchestra/bin`: bench/README.md, bench/bench.py, bench/worker.py only (merge 06aa7879, P4-W2).
- Brief: orchestra/briefs/P4-A-gate-auditor.md
- Verdict: PASS-WITH-ISSUES (session 2): no blocker; one major (I8-1, report content of G4.6 / G4.7, not a pass / fail gate); the rest minor. See the Verdict section.
- `python3 -I orchestra/bin/verify_manifests.py check` (session 1, at 1c732215): "manifests OK", exit 0. Working tree clean
  apart from this file. Session 2 re-ran it at 1c732215: "manifests OK", exit 0.

Results read (all clean, mode canonical, no mode_reasons, self_checks fork_origin
/home/danliba/parcels-gpu/src/parcels/__init__.py, fork_from_checkout true, default prefix and lockdir):
gpu seq 75 (5d05285c, 263/263 passed, exit 0), harness seq 76 (72/72), kelpstep seq 77 (218/218), runloop seq 78 (116/116).
Earlier gpu runs used for history: seq 16 / 17 (stub runs), 60-68, 73, 74.

Scratch work (outside the repo, /tmp/claude-1000/.../scratchpad): mut_ir.py (mutation of the FK11 (2) IR scanner on
synthetic IR plus a compile-only check, CUDA_VISIBLE_DEVICES="", no launch), and read-only results readers. No suite was run
in session 1; the existing gate evidence was used. Session 2 (P4-AUD2): numdiff.py (tolerances.yaml / gates.yaml compared
leaf by leaf at gate-P3, 765739b5 and HEAD via `git show`), read-only readers of results, gate files and perf JSONs.
No suite was run in session 2; the clock scan of item 7 was re-applied by importing the frozen helper (no pytest, no GPU).

## Checklist

1. Device numerics against the contract: DONE (session 1). No blocker / major. Issues I1-1 (minor), I1-2 (minor).
2. CUDA context lifecycle repairs: DONE (session 1). Issues I2-1, I2-2, I2-3 (all minor).
3. Run path, I/O and integration: DONE (session 1). Issue I3-1 (minor).
4. Frozen-test changes since be7ad1e5: DONE (session 1). No unapproved loosening. Issue I4-1 (minor).
5. Tests can fail and exercise their claims: DONE (session 1). Issues I5-1, I5-2 (minor).
6. Manifests and edit history: DONE (session 2). Manifests OK; no number or gate changed outside approved decisions. Issue I6-1 (minor).
7. Gate evidence: DONE (session 2). Evidence clean at 5d05285c, all expected ids, no override; the bench/ change needs no gpu re-run (clock scan re-checked at HEAD). Issue I7-1 (minor).
8. Report gates G4.6 / G4.7: DONE (session 2). Present in substance; the 30-trajectory caveat is missing from both reports (I8-1, MAJOR, not a gate failure); fields missing (I8-2, I8-3, minor).
9. Float64 leaks, GPU-only and long-horizon behaviour; Phase 5 notes: DONE (session 2). No float64 leak / float32 arithmetic on the device path; VRAM headroom ample; Phase 5 notes written. Issue I9-1 (minor).
10. Process deviations: DONE (session 2). Unattended run and merge holds followed the rules; Issues I10-1, I10-2, I10-3 (minor).

---

## Item 1. Device numerics against the contract

Math mode (FK9 / FK10 / FK11):
- Every `cuda.jit` under parcels.gpu.cuda is literal `fastmath=False, lto=False, cache=True` (e.g. _rn.py:16-46,
  _mathfn.py:17-47, _rngdev.py:90-158, _wdev.py:74/93); gpu seq 75 test_fk11_3 passed, 8 modules scanned.
- FK9 / FK11 (1): the twin PTX of 10 kernels / 12 signatures (incl. the run-path float32-record signature of
  _kelp_step_kernel) has only allowed float instructions (30,108 read), seq 75 test_fk9_fk11_1. The allowed list
  (tests/contract/gpu/_g43lib.py:18-31) holds `fma` as forbidden; `cvt.f64.f32` is the only float32 conversion allowed.
- FK10 / M2: the plain float64 `a*b+c` IS contracted to fma by NVVM on this stack (seq 75 math_probes: report_m2_plain
  gpu 0xbc30000000000000 vs cpu 0x0, reported not gated, as the contract says); the kernels use the `_rn` helper forms and the
  helper form probe is 0 (test_m2_... passed). So the gated bit-identity depends on every product / sum going through the
  helpers; the twin PTX scan is what enforces that (an unhelped mul+add shows as fma.rn.f64).
- FK11 (2), libdevice set: 12 symbols incl. `__nv_fabs` (D-148 / OPEN-83, decided D-150, written D-151;
  _g43lib.py:83-84). fabs is exact (sign-bit clear), so the addition cannot create a CPU/GPU difference; FK9 already allowed
  `abs.f64`. Accepted.
- OPEN-82 regex widening `@"?(__nv_\w+)"?` (_g43lib.py:99): verified by scratch mutation (mut_ir.py): quoted and unquoted
  `__nv_fast_cosf`, quoted `__nv_fabsf`, quoted `__nv_exp` are all reported; quoted `__nv_fabs`, `__nv_cos`, `__nv_dmul_rn`
  are not; `fadd fast`, `fmul contract`, `llvm.fma.f64` are reported. Before the widening the production scan could not see
  any quoted symbol (that is how `__nv_fabs` went unseen until P4-T5c).
- OPEN-75 claim checked independently (scratch compile with numba-cuda 0.30.4, cc 8.6, no device): `ir_findings` gives the
  SAME result for fastmath=False and fastmath=True on a float64 `a*b+c` kernel (none) and on a float64 `math.cos` kernel (none);
  only float32 code shows it (`__nv_cosf` -> `__nv_fast_cosf`). So the production IR scan cannot detect fastmath=True on the
  float64 kernels; see I1-1.

FK4 in-kernel time blend (after OPEN-84 (a)):
- test_fk4_2 now compares device_step (in-kernel BLEND, alpha 0.37) with the GPU's own parity `kelp_rk4_step` on
  `vel = _blend_record(A, B, 0.37)` (the CPU blend function as input builder), every particle of p2 start_h000.npz, abs 0
  (test_g43_time_blend.py:156-179). Seq 75: passed, n_particles_compared 10000, with a non-vacuity assert (:179).
- The gate set as a whole still proves FK4 and GPU-vs-CPU agreement: (a) fk4_1: step scalars (alpha_c, beta_c, modes) equal
  the CPU expressions on 144 steps x 4 sequences (seq 75 extras); (b) fk4_2: the in-kernel blend arithmetic equals the CPU
  `_blend_record` bit for bit, isolated from geometry; (c) fk4_3: alpha 1e-13 / 1-1e-13 select A / B exactly (0 differing);
  (d) per_step (parity API) 9000/9000 positions bit-identical at all 11 start states (diagnostics differ <= 8.3e-17, the FK8
  cos, reported); stages 2-4 blend inside every step (alpha_c = c*dt/dt_to_next != 0); (e) trajectory (run path, blended every
  step, 720 steps): day 10 8998/9000 bit-identical. A wrong blend would move particles far beyond the observed 4e-10 m. What
  was lost: the GPU first-stage diagnostics at alpha 0.37 are no longer compared with the CPU oracle F-C (D-149 shows they
  differ by 1 ulp at 190/10,000 latitudes via FK8's cos). Approved contract change (D-150, D-151); no issue.

G4.1 (seq 75 test_g41_trajectory day10): main n 9000, n_bit_identical 8998, h median 0, p95 0, max 3.9478e-10 m, v all 0;
codes identical at every matched time for main / edge sets; 600,000 compared points, all finite. tolerances.yaml
P4.G4.1 day10 (:1341-1360): h median 0.1 / p95 1.0 / max 10.0 m, v 0.01 / 0.1 / 1.0 m, exact_expected false "libdevice cos,
M4, M7". Consistent with the thresholds and with the stated reason (a last-bit cos difference seeding growth). See I1-2 for
what the thresholds would not catch.

RNG RG1-RG7: hash and uniforms 0 differing vs KELP (rr2_2), CPU twin = KELP bitwise (rr2_1), normals max rel 4.86e-16 /
3 ulp vs P4.G4.2 rng_normals rel 1.8e-15 (tolerances.yaml :1624-1641), k2 = 2^63+1 tuples (rr2_5), restart hash in a new
process, int64 keys refused on both builds, the hash PTX has no shr.s64 and no float op before cvt.rn.f64.u64
(test_rg3_rg7..., _g43lib.py:68-80). All pass in seq 75.

W on the device: w_from_continuity / surface_fix / w_at_seam twins 0 failing of 7,418,970 points, records 0 and 10, all four
WSource x WSurface pairs; record_upload u, v, w 0 failing (seq 75). FILE: the slot keeps the stored float32 values and a float32
staging array for the file W (_devrun.py:194-199, 204-226), widened on the device; MERGE_SPEC v1.50 RT1 (:2551) and v1.19 B3
(:1424) allow exactly that. The twin `w_at_seam` now accepts a float64 `w_file_up` and equals the CPU (W9, OPEN-77).

DS7 / plan / ledger: 47 B per slot (43 SoA + 4 launch list, _device.py:296-303), ds7 / bh7 / as1-as5 / cs1-cs3 tests pass;
GS1 ledger peak 610,713,468 B = 2,500,000 x 47 + 4 x 117,539,760 + statics 23,054,428 (exact; seq 75 vram tests).

JIT key `_kelp_step_kernel:run_path_f32` (_device.py:304, :520): a label for the run path's argument signature, in which
the six u, v record arrays are float32 (the stored values; `step_kernel_signature`, _kernels.py:1162-1173: `recs = (rec,)*6 +
(f8,)*3`, w float64). The only float32 operations allowed in the PTX are loads and `cvt.f64.f32` (exact widening). Allowed by
v1.4 K2, v1.17 M3, v1.50 RT1, B3. No float64 leak or float32 arithmetic found on the step path.

Issues:
- I1-1 (minor): fastmath=True on the float64 production kernels is invisible to the IR scan (confirmed by scratch compile)
  and the FK11 (1) twin is compiled with a hard-coded `fastmath=False` (src/parcels/gpu/cuda/_kernels.py:1213), so it does
  not reflect the production dispatcher's options either. The only guard is the source scan's literal `fastmath=False`
  (FK11 (3), _g43lib.py:149-167). Stated in MERGE_SPEC FK11 (2) note (D-143 (2)), so not a contract breach. Effect on this
  toolchain is small (float64 fastmath only changes float32 NVVM options; M3 probes pass), but a runtime check of every
  production dispatcher's `targetoptions["fastmath"] is False` would close it. Phase 5 / numba-cuda upgrade note.
- I1-2 (minor, contract observation, no breach): the day-10 thresholds are 8-10 decades above the achieved 3.9e-10 m and
  the bit-identical count (8998/9000) is reported, not gated. A regression to, say, mm-level systematic separation would still
  pass G4.1 trajectory (per_step 1e-6 m per step would likely catch it, per_step is gated at abs 1e-6 m). Recommend Phase 5
  keeps n_bit_identical as a tracked figure (regression signal).

## Item 2. CUDA context lifecycle repairs (src/parcels/gpu/cuda/_context.py)

What they touch (numba-cuda 0.30.4, cuda-core 1.2.2, cuda-bindings 12.9.10; pixi.lock:432, :437, :439):
- `ensure_live_context` (:26-52): numba `driver.devices`, `Device.primary_context`, the private `Device._dev` (cuda.core
  Device) and its private `_has_inited`, `_context`; driver `cuCtxGetCurrent`, `cuDevicePrimaryCtxRetain/Release`; constructs
  numba `Context(weakref.proxy(dev), handle)` itself.
- `install_reset_hook` (:111-143): monkeypatches numba `driver.Context.reset` for the whole process (installed on the first
  `ensure_live_context()`, i.e. in every GPU run: _device.py:168, :315, :386, _io.py:282, _devrun.py:40, _ledger.py:51).
- `retire_deallocations` (:78-93): `_PendingDeallocs.add_item` shadowed, private `_cons`, `_size`.
- `_drop_launch_configurations` (:96-108): `CUDADispatcher.configure.cache_clear()` (class-level lru_cache).
- `_rebind_library` / `_rebind_all_libraries` / `live_kernel` (:151-220): private `CUDACodeLibrary._cufunc_cache`,
  `_cubin_cache`, `ObjectCode.code_type` / `from_<kind>` / `code` / `name` / `symbol_mapping`, `dispatcher.overloads`,
  `_codelibrary`; a `gc.get_objects()` sweep at every reset; `_RETIRED` keeps old ObjectCodes for the process lifetime.

On another numba-cuda version: pixi.toml:72 pins `numba-cuda >=0.30` (lower bound only); only the lockfile fixes 0.30.4.
Most accesses are guarded with `getattr(..., default)` or `except Exception: pass` (:107, :135, :184), so on a changed
layout they silently become no-ops and the original failures return (CUDA_ERROR_CONTEXT_IS_DESTROYED, INVALID_HANDLE,
segfaults in stream finalizers), but only in a process that calls `numba.cuda.close()` and then uses the device again (the
test harness, CX5); the production run path never closes. The unguarded imports / `drv.Context.reset` access would fail
loudly. No version assertion anywhere. -> I2-1.

Can they hide a real device error? Not in the paths read: the wrapped reset calls the original in `try/finally`, so a
CUDA error from the reset propagates; `ensure_live_context` re-retains only in one exact state (numba knows the device, no
primary context, main thread, nothing current, same handle; otherwise it undoes and returns False) and never retries an
operation or re-runs a kernel; `live_kernel` only reloads modules. The swallowed exceptions are layout errors of
`cache_clear` / the rebind sweep, not CUDA_ERROR_*. One silent-failure path exists, see I2-2.

Order independence: since the B2c3 fix (D-139) the full gpu suite ran 5 times in the canonical order without segfault or
context errors: seq 67 (251/263, failures all OPEN items), 68 (253), 73 (255), 74 (262/263), 75 (263/263). Before: seq 63
(99 failed, chain reaction), 65 / 66 exit -11 (segfault). No shuffled, reversed or -k subset run exists after the fix. -> I2-3.

Issues:
- I2-1 (minor): the repairs depend on private internals of numba-cuda 0.30.4 / cuda-core 1.2.2, while pixi.toml:72 allows any
  numba-cuda >= 0.30; a lock update would silently disable the repairs (getattr / except guards). Recommend pinning
  numba-cuda (and cuda-core) exactly in pixi.toml, or a version assertion in `_context` that fails loudly.
- I2-2 (minor): the global `Context.reset` hook also fires on a direct `numba.cuda.current_context().reset()` (numba
  driver.py:1079, a public way to free memory that does not destroy the context). The hook then retires the live context's
  deallocation queues (_context.py:131, :78-93), so every later deferred free in that context (cuMemFree, cuMemFreeHost,
  stream / event destroy) is dropped without error: a silent device / pinned memory leak for the rest of the process. Not
  reached by the fork or the tests (no `.reset()` call in src/); reachable from user code, e.g. notebooks. By reading only
  (numba-cuda driver.py:567-574 vs :1079-1093); no GPU scratch run. Recommend retiring the queues only when the reset comes
  from `Device.reset` (primary context released) or when the context handle is no longer active.
- I2-3 (minor): "order-independent" is shown only for the canonical order (seq 67-75); no evidence for other orders.
  Recommend one reversed-order or randomised gpu run in Phase 5.

## Item 3. Run path, I/O and integration

All from gpu seq 75 unless stated:
- Device run API and no silent fallback: `check_cuda_usable` raises ValueError naming PARCELS_KELP_DEVICE and the CUDA
  error (_device.py:307-320, K3 (1), DM5); trajectory test_the_run_used_the_gpu_path...; run_path DM4 (CPU kelp_rk4_step and
  _blend_record monkeypatched to raise, a 1-day GPU run completes); pb5 kelp_launch_stats refuses a set not run on the GPU.
- CPU -> GPU resume (RD5, P4.G4.1 cpu_to_gpu_resume): day 10 main h / v median, p95, max all 0.0; codes equal at all 30
  matched times; bookkeeping exact at the resume; the resume cold-loads idx_a then idx_b (loads [5, 6]). GPU -> CPU: runs,
  reported (edge_surface v max 5.3e-15). RD1-RD3 pass (members bitwise, 43 B per slot download, build cuda / cpu, plan
  refusal before allocation).
- Restart / rerun (G4.2): case i-iii bit-identical to the unbroken run incl. output rows (O13) and a 1-ulp test of the test;
  rr1 rerun with permuted slots in a new process bit-identical per particle_id with a 1-ulp negative control; prefetch delayed
  / depth3 / pageable runs equal the default bit for bit, delayed run has late_count > 0 (test of the test).
- O1 (P4-B3b, c7ce8900): src/parcels/_core/particlefile.py:207-212 writes one row group per non-empty write
  (`row_group_size=table.num_rows`). Output seq 83 80/80 incl. test_o1_one_parquet_file_one_row_group_per_write. See I3-1.
- GS1 (OPEN-81): tests/contract/gpu/_gs1_child.py:132 deletes only even particle_id at age >= 43200 s, as the amended row
  (D-143 (1)); LT1 >= 72 timed step launches passed (887 launches, 878 timed); TM3 per-step median 0.142 s, p95 0.294 s.
- G4.4: ledger peak == plan total exactly (610,713,468 B; 13.6 % of the B6 bound); device-wide peak - baseline 637,534,208 B
  (reported). G4.5: longest timed launch 0.128 s (`_soa_gather_kernel` step 16, n 262,144) < 0.5 s; cold JIT 19.3 s
  (`_kelp_step_kernel:run_path_f32` 18.0 s), warm 0.46 s; the cold run started from an empty cache dir and created files (SU1,
  after OPEN-80's harness change 0f79d9b6, audited in item 6).
- Stock Parcels path (`git diff gate-P3..HEAD -- src/parcels/_core`, 2 files, +24 / -2): (a) particleset.py:418-421, 508-519
  MX1 `_check_path_not_mixed` raises only when a set that ran on one path executes the other; a pure stock set (`on ==
  "stock"`) is unchanged. (b) particlefile.py:207-212 O1 change applies to the stock path too. -> I3-1.

Issues:
- I3-1 (minor): the O1 fix changes stock Parcels' file layout: a stock write of more than 1,048,576 rows was split by pyarrow
  into several row groups and is now one row group (values unchanged; writer memory for one large row group grows). MERGE_SPEC
  O1 (:2078) says the stock ParticleFile class is shared and "one row group per write", and the change was made under D-140
  (1) (unattended, ratified D-142), so it is approved in substance, but no decision names the stock-path effect and no test
  covers a stock write over 1 Mi rows. Recommend a line in DECISIONS / the Phase 4 summary.

## Item 4. Frozen-test changes since the Phase 4 freeze be7ad1e5

`git log be7ad1e5..HEAD -- tests/`: f64048a0 (P4-T4h), 4be71dc2 (P4-T4i), 48bddf92 (P4-T5b), 90ed1f6c and ff7a3e38
(P4-T5c), 5d05285c (P4-T6b). `git diff be7ad1e5 HEAD -- tests/`: 14 files, +104 / -75 (13 plus MANIFEST). Every change:

| # | File:line (now) | Before -> after | Reason | Judgement vs contract rows | What wrong impl. now passes |
|---|---|---|---|---|---|
| 1 | gpu/_g42lib.py:201-230 `reader_hook` | patched xarray `ImplicitToExplicitIndexingAdapter.get_duck_array` on the reader thread, `fail=` any read -> wraps the contracted hook `parcels.gpu.device._device.read_record_host`, counts calls / records / threads, `fail_at_record` | OPEN-70 / 71 (a), D-126, D-127 (1) | EQUIVALENT for RT6 / RT7 (delay still proven to reach the reader: test_rt6 asserts late_count > 0, test_g42_prefetch.py:77); the hook is a contracted name (MERGE_SPEC RT4 (i)-(iii)) | an implementation reading forcing outside `read_record_host` would make the delay vacuous, but late_count > 0 would then fail |
| 2 | gpu/test_g42_prefetch.py:123-131 RT4 | 1 execute of 4 steps, any read fails, message has "record" -> RR4 protocol (36 + 72), failure at record 3, message must contain `record 3` | OPEN-71 (a), D-127 (4) | STRICTER | none found |
| 3 | gpu/_g43lib.py:83-84 ALLOWED_LIBDEVICE | 11 -> 12 symbols (+ `__nv_fabs`) | OPEN-83 (a), D-150, D-151 (2) | LOOSER, by an approved contract change (MERGE_SPEC FK11 (2), M4); exact function | a kernel using fabs (exact) only |
| 4 | gpu/_g43lib.py:99 regex | `@(__nv_\w+)` -> `@"?(__nv_\w+)"?` | OPEN-82 (a), D-146 | STRICTER (quoted symbols were invisible; verified by scratch mutation) | none |
| 5 | gpu/conftest.py:62 HD3_FILTER | `error:Host array...` -> `error:.*Host array...` | OPEN-76 (a), D-142 | STRICTER: before, the filter never matched (ESC[1m prefix), so HD3 was not enforced in any gpu test (D-133) | none |
| 6 | gpu/test_g43_ptx_scan.py:159-174 FK11 (4) fastmath self-test | float64 `plain` kernel with fastmath=True expected IR flags (impossible on numba-cuda 0.30.4, confirmed) -> float32 cos with fastmath=True, asserts `__nv_fast_cosf` in IR and a finding | OPEN-75 (a), D-142, D-143 (2) | EQUIVALENT (a self-test that could not pass replaced by one that exercises the scanner); the residual blind spot is I1-1 | n/a (self-test) |
| 7 | gpu/test_g41_wfield.py:119-123 | GPU w_at_seam must REFUSE float64 w_file_up -> must ACCEPT it and equal the CPU bitwise | OPEN-77 (a), D-142; MERGE_SPEC W9 (:923) always allowed float64 | LOOSER than the old test, but the old test contradicted W9 / DM3; now conformant and adds a bitwise check | a GPU that accepts float64 w_file_up (intended) |
| 8 | gpu/test_g44_soa.py:203-205 | `_free(dsoa)` (could not drop the caller's ref) -> `del dsoa; gc.collect(); synchronize()` | OPEN-78 (a), D-142 | EQUIVALENT (test defect; same assertion on freed bytes) | none |
| 9 | gpu/_gs1_child.py:5-6, :132 | lifetime deletes all at 12 h (run ends at step 35) -> only even ids | OPEN-81 (a), APPROVED CONTRACT CHANGE D-142, D-143 (1) | EQUIVALENT / STRICTER in coverage (72 steps timed, RETIRED slots and HD2 (iv) sync still occur, peak 2,000,000 unchanged) | none found |
| 10 | gpu/test_g43_time_blend.py:144-179 fk4_2 | F-C start state (after-step positions, OPEN-79) + compare to F-C's CPU u, v, w with a start-element filter -> p2 start_h000.npz start state, compare to the GPU parity step on the CPU-blended field, every particle, abs 0 | OPEN-79 (b) D-142 / D-143 (3); OPEN-84 (a) D-150 / D-151 (1) | For FK4 (the blend) STRICTER (no filter, every particle, isolated); for GPU-vs-CPU diagnostics at alpha 0.37 LOOSER, by an approved contract change, covered by per_step / trajectory (item 1) | a device geometry error shared by device_step and the parity step would pass THIS test, but fails per_step / trajectory |
| 11 | gpu/test_g43_time_blend.py:182-196 fk4_3 | alive mask from F-C after-step status -> from the start state | OPEN-79 (b) | EQUIVALENT (correct mask) | none |
| 12 | gpu/test_g44_plan.py:90-92 AS2 | "MERGE_SPEC v1.51 AS2" searched in `digits(msg)` (spaces stripped, could never match) -> in the raw message | D-128 (3) | EQUIVALENT (test defect) | none |
| 13 | kelpstep/test_g23_run_config.py:187-232 (5 sites), test_g23_user_script.py:118 | C6 line must END with `mesh_source=<x>` -> `mesh_source=<x>` is a whitespace field | D-128 (1); v1.47 DM5 appends `device=` at the end (approved D-104) | slightly LOOSER in position only (the field may appear anywhere); the line end is asserted by test_cx1_a | an implementation placing mesh_source elsewhere on the line (immaterial) |
| 14 | runloop/test_g33_resume.py:73 | exact `... at step 360` -> exact `... at step 360 device=cpu` | D-128 (2); v1.34 CK11 / v1.54 RD2 (D-106 (4)) | STRICTER (exact line incl. device) | none |

Hand-edited MANIFEST lines of ff7a3e38 (P4-T5c): the two lines it wrote (_g43lib.py 33b647ec..., test_g43_ptx_scan.py
392166ee...) equal `sha256sum` of the files at HEAD; P4-T6b's later freeze (5d05285c) and `verify_manifests.py check`
("manifests OK") agree. test_g43_time_blend.py (cdb54f92...) also matches.

Did any change loosen a check? Yes, three, each tied to an approved decision: #3 (`__nv_fabs`, contract change D-150 /
D-151), #7 (old test contradicted W9; human decision D-142), #10 (GPU-vs-CPU diagnostics at alpha 0.37 moved out of
time_blend, contract change D-150 / D-151). #13 is a position-only relaxation from an approved contract change (DM5, D-104)
via D-128. No loosening without an approved contract change found.

Issue:
- I4-1 (minor): every change after be7ad1e5 was made by a re-freeze; three of the re-freezes (48bddf92, 90ed1f6c / ff7a3e38,
  5d05285c) were not followed by a stub-build run of the changed tests (P4-T5b report line 32: "No stub-build re-run of the
  changed tests"), and ff7a3e38 hand-edited two manifest lines (hashes verified correct above). Process point for item 10.

## Item 5. Tests can fail and exercise their claims

Stub-failure records:
- Final stub run gpu seq 17 (2cc89626, dirty main, the uncommitted freeze tree, P4-T4e): 263 tests, stub 246, assert 0, code 0,
  other 0, 17 passed on stubs. The 17 are 11 test_g41_parity_api signature checks against the contracted stubs and 6
  test_g41_reference fixture / static-scan checks (P4-T4c report lines 31-34; D-123 (3)). Both kinds are static by design
  ("code under test: none", v1.66) and can fail (signature drift, a fixture hash mismatch, a planted CR7 form:
  test_cr7_scan_reports_each_planted_form).
- P4a tests (G0.1b, G0.6b, G0.1c, G2.1b, G2.3b, G3.1a, G3.3a): kelpstep seq 6 212 pass / 6 fail (stub 2, assert 4), runloop seq
  7 109 / 7 (assert 7), output seq 8 75 / 5 (P4-T4b report :29-40, "reconstructed"); gpu-lock stub-failure gap fixed in
  check.py by P4-T4d (seq 16: stub 177, other 0). Detail of the P4a gate is item 7.
- Tests changed after the freeze were not stub-run (I4-1); I checked their failability by reading and by scratch mutation of
  the IR scanner (item 1).

Do the gpu tests check what tolerances.yaml P4 / P4a say?
- Tolerances are read from orchestra/contracts/tolerances.yaml (`_gpulib.tol`, tests/contract/gpu/_gpulib.py:47-62; "no
  number of the contract is typed here"); g44 / g45 files have `test_the_tolerance_entries_are_the_contract_values`. No
  `allclose`, `isclose`, `rtol`, `atol` or `approx` anywhere under tests/contract/gpu/; no `skip`, `xfail` or `importorskip`
  (conftest.py:34: fail at collection, never skip). One typed figure: BAND_DEG = 1.0e-9 (test_g41_find_elements.py:15), equal
  to the FK6 / P4.G4.1 find_elements band; not a loosening.

Plausible wrong implementations:
- Device step silently falling back to the CPU: caught (trajectory "used the GPU path", DM4 monkeypatch-to-raise of the CPU
  step and blend, HD4 transfer counts per direction, pb5 refusal for a set not run on the GPU, `check_cuda_usable` raises).
- Ledger computed from the plan rather than measured: largely caught: `device_alloc` is the only `cuda.device_array` in src/
  (src/parcels/gpu/cuda/_ledger.py:52), the probe test moves current_bytes by exactly 1,000,000 and back, DS1 books 43c + 4c
  and frees them, ledger peak == plan total. But an allocation outside `device_alloc` would not fail any gated test: device_wide
  (cuMemGetInfo) is reported only (seq 75: 26.8 MB above the ledger) and no static scan forbids `cuda.device_array` /
  `to_device` outside _ledger. -> I5-2.
- Clock scan missing bench/: no. ROOTS = ("src/parcels/gpu", "src/parcels/kelp", "bench")
  (tests/contract/gpu/test_g45_clock_scan.py:12), rglob of *.py (_g45lib.py:197-201), 36 files in seq 75; self-tests with
  plantings pass. It flags only `time.time` / `time_ns` / `datetime.now` differences (_g45lib.py:122-150); bench/ uses
  `time.perf_counter` (bench/worker.py:27-105), which TM1 allows. The post-gate bench change is item 7.
- Tests of the test present and passing in seq 75: 1-ulp plantings (rr1, launch_shape, restart case ii), CR2 / CR6 plantings,
  planted code change in edge_codes, a hook that moves z (bio_hook), scanner plantings (source / PTX / IR / clock), delayed-reader
  late_count, fk4_2 non-vacuity.

Issues:
- I5-1 (minor): see I4-1 (no stub run of the post-freeze test changes); mitigated by in-test guards and the scratch mutation.
- I5-2 (minor): no gated check that every device allocation goes through the ledger (device_wide reported only; no source
  scan). True today by reading src/; a Phase 5 regression would go unseen. Recommend a source-scan row or gating device_wide
  minus ledger below a stated bound.

## Item 6. Manifests and edit history (session 2)

- `python3 -I orchestra/bin/verify_manifests.py check` at 1c732215 (session 2): "manifests OK", exit 0; working tree clean
  apart from this file. `git diff --stat 5d05285c..HEAD -- src tests bench tools orchestra/contracts orchestra/bin`: bench/
  only (README.md, bench.py, worker.py; item 7).
- Contract / infra commits gate-P3..HEAD (`git log -- orchestra/contracts orchestra/bin`): f48fe017 (D-097), 765739b5
  (Phase 4 rows, D-104), 24951c37 (D-110 / D-111 / D-112 / D-113), 084214bb (D-116..D-120), 3393243c (D-125 / D-127),
  0f79d9b6 (OPEN-80, human), 52bbf87f (D-143 / D-144), 917ac30e (D-151). Each commit message names its decision; each
  decision is human-approved (D-097, D-104, D-110, D-111, D-118, D-126, D-142, D-146, D-150) or a written-up D-054
  clarification (D-112 (4), D-113 (2), D-119, D-120, D-125, D-143 (2)-(4), D-151 (3)).
- Number check, independent of the change logs (scratch numdiff.py: every leaf of tolerances.yaml / gates.yaml at
  gate-P3, at the approval commit 765739b5 and at HEAD, compared key by key):
  - tolerances.yaml: gate-P3 -> HEAD 928 -> 1436 leaves; NO pre-existing leaf changed in value (the P4 rows that existed
    as proposals at gate-P3 kept every number). 765739b5 -> HEAD: 0 numeric / boolean changes; 7 text leaves changed
    (P4.G4.1 run_path quantity (D-120), P4.G4.2 prefetch_determinism horizon / quantity (D-127, OPEN-70 / 71 (a)), P4.G4.3
    time_blend dataset / quantity / reason / reference (D-143 (3), D-151 (1))). All seven trace to a decision; abs / rel /
    metric / exact_expected unchanged.
  - gates.yaml: gate-P3 -> HEAD 207 -> 307 leaves; changed values: suites data / conversion / wfield heavy false -> true
    (D-097, human), suites kelpstep peak_rss_gb 3.3 -> 8.2 (D-111, human; descriptive), and the notes of P3a G2.1a,
    kelpstep and runloop (text). No gate membership, kind, test path or report path of an existing gate changed.
    765739b5 -> HEAD: only the kelpstep peak and the two notes.
- D-054 clarifications, pure or not:
  - D-143 (1) GS1 "even ids only" is NOT a clarification and is not presented as one: it is the human-approved contract
    change OPEN-81 (a) (D-142), marked "APPROVED CONTRACT CHANGE". Pure as written: counts, W10, dt, seed, capacity, depth
    unchanged; it changes the workload (half the particles survive the day) to make LT1 / TM3's 72 steps reachable.
  - D-143 (2) FK11 (2) note (OPEN-75): asked for by the human (D-142 "architect clarifies in FK11 (2) what the IR scan can
    detect"). It documents a coverage limit rather than changing a check (that limit is I1-1).
  - D-144 (2) / D-151 (3) FK10 "source scan of FK11 (2)" -> "(3)": a pure pointer fix, no test effect.
  - D-120 (1) RT8: "{r: 1} for every window record, plus, on the GPU build only, at most that one record with count 1"
    widens the expected set by one prefetched record. It is implied by the human's D-118 (OPEN-68 (b): RT3 prefetches the
    next record after the last bracket), so it is a consequence of an approved decision, not a free loosening; but it is
    a change of an expected value presented as a D-054 clarification (compare D-101's ruling on D-090) and has not been
    ratified (I6-1).
  - D-113 (2) (a) DM7 import order, (b)-(d) host / status / report-path text: pure.
- Ratification: the human ratified D-101 (Phase 3), D-121..D-125 (D-126), D-132..D-141 (D-142). Conductor / architect
  decisions of Phase 4 with contract or frozen-test effect and NO recorded ratification: D-106 (approval passes), D-112 (4),
  D-113 (2), D-114 (P4-T3 frozen-test changes), D-115 (F-C / F-R approved as golden test data by the conductor; D-010 /
  D-043 allow it), D-119 / D-120 (clarifications "for the human's ratification"), D-128 (stale frozen-test fixes, items 4
  #12-#14), D-143 (2)-(4) and D-151 (written-up human decisions), D-144 (2). None changes a number; they belong on the
  Phase 4 gate summary's "decisions to ratify" list. -> I6-1.
- OPEN-80 harness change 0f79d9b6 (author danliba, the human, as D-142 required): one line, orchestra/bin/run:24
  `export NUMBA_CACHE_DIR="${NUMBA_CACHE_DIR:-$HERE/.numba_cache}"`, and the INFRA line for orchestra/bin/run
  162fbf1c... -> a4ef8346...; `sha256sum orchestra/bin/run` at HEAD = a4ef83465c63...f3df9e = INFRA.sha256:6. No other
  INFRA line changed. Risk as stated in D-140 (2): an inherited NUMBA_CACHE_DIR would now be used; none is set in this
  environment (`env | grep -c NUMBA_CACHE_DIR` = 0) and gpu seq 75's SU1 shows the cold child started from an empty
  directory (item 3). The commit carries a Co-Authored-By trailer (item 10).
- Golden / test manifests: tests/MANIFEST.sha256 last re-frozen at 5d05285c (P4-T6b); tests/golden/MANIFEST.sha256 at
  bae2d3ce (F-C / F-R, D-115; 112 files); unchanged since. The hand-edited lines of ff7a3e38 are covered in item 4.

Issue:
- I6-1 (minor): Phase 4 conductor / architect decisions with contract or frozen-test effect not yet ratified by the human
  (D-106, D-112 (4), D-113 (2), D-114, D-115, D-119, D-120, D-128, D-143 (2)-(4), D-144, D-151 and the scheduling ones
  D-129..D-131, D-145, D-148, D-149, D-154, D-155). D-120 (1) changes an expected value (RT8 +1 record on the GPU) under the
  D-054 label; it follows from D-118 but should be ratified as an expected-value change, as D-101 did for D-090.

## Item 7. Gate evidence (session 2)

Gate files (read with scratch readers gates_read.py / res_read.py):
- gates-P4-5d05285c61.json: commit 5d05285c61, branch main, dirty false, mode canonical, mode_reasons [], tree_fp e3b0c442...
  (sha256 of the empty input: no diff, no untracked file). G4.1-G4.5 PASS, all on gpu seq 75 (exitstatus 0), failing /
  missing / unexpected empty; expected_count 125 + 35 + 34 + 43 + 26 = 263 = the whole gpu expected-id file. G4.6 / G4.7
  kind R, result REPORT (item 8).
- gates-P4a-5d05285c61.json: same commit / tree / mode. G0.1b (4), G0.6b (5), G0.1c (2) on harness seq 76; G2.1b (25), G2.3b
  (19) on kelpstep seq 77; G3.1a (4), G3.3a (10) on runloop seq 78; all PASS, nothing failing / missing / unexpected.
- The older gates-P4a-9129c03732.json (dirty true, 2026-11-29) FAILS (missing test files of G2.1b / G2.3b / G3.1a / G3.3a): a
  pre-BUILD run, superseded, not evidence for the gate.

Evidence records: gpu seq 75 (263 passed), harness 76 (72), kelpstep 77 (218), runloop 78 (116): each at 5d05285c61 / main,
dirty false, canonical, mode_reasons [], exitstatus 0, kexpr None, dataset peru, no override variable set in orchestra_env,
self_checks fork_from_checkout / lockdir_default / prefix_default true with fork_origin
/home/danliba/parcels-gpu/src/parcels/__init__.py (the main checkout), tree_fp = tree_fp_end = e3b0c442..., golden manifest
ca27d60a..., derived 9f5892ce..., pytest_cmd `<suite dir> -p pytest_results -q -rfEs` (no selection). gpu true / heavy true for
gpu; heavy true for kelpstep / runloop (peak RSS 7,920 / 5,109 MB). VERIFY data 79 (35), mesh 80 (13), conversion 81 (183),
wfield 82 (84), output 83 (80): all passed, same hygiene fields, at 3bde7c93 / 0c59797b / f611bd06, whose
`git diff --stat 5d05285c <head> -- src tests bench tools orchestra/contracts orchestra/bin pyproject.toml pixi.toml
pixi.lock` is empty (code-identical to the gate head).

Can `check.py gates P4` / `gates P4a` pass on stale, partial, dirty or other-data evidence? (tests/check.py:438-644)
- Stale / other commit: `reject_reason` requires the same commit and branch (:442-443), the same tree fingerprint at the start
  and the end of the run (:471-472; `git diff HEAD --binary` plus untracked non-ignored files, :115-122), the same
  tests/conftest.py / tests/contract/conftest.py / pyproject.toml hashes (:473) and the same derived / golden manifests
  (:475-477). Ignored files (.pixi, .numba_cache) are outside the fingerprint; the env is pinned by the tracked pixi.lock and
  the prefix_default self-check.
- Partial: a -k run, PYTEST_ADDOPTS / PYTEST_PLUGINS, or -k / -m / -x / --lf / --sw / --deselect / --maxfail on the pytest
  command is refused (:460-468); a killed or empty run is refused (:440-441); every expected node id of the gate must be present
  (`missing`, :617) and nothing unknown may appear (`unexpected`, :619); a whole-suite gate also needs pytest exit 0 (:624).
- Dirty: allowed only through the fingerprint (a dirty tree can be evidence for exactly that dirty tree, :580-581); the P4 /
  P4a files are dirty false with the empty-input fingerprint.
- Other data: dataset must be "peru" (:462) and no ORCHESTRA_DERIVED / RAW / GOLDEN / P0_DATASET variable set (:469-470).
- Overrides: canonical mode refuses any override variable and a failed self-check (:451-457).
- One weak point: an `xfail` outcome counts as a pass (:616, `o not in ("passed", "xfail")`). No `xfail` marker is in
  tests/contract (grep), the test files are under the MANIFEST, so it cannot be used without a re-freeze; `skipped` counts as a
  failure. -> I7-1 (minor).
- Not recorded in the results: GPU model / driver / CUDA version (the perf JSONs carry them, item 8). The gate evidence would not
  show a run on another GPU. Observation for Phase 5 (item 9).

The bench/ change after the gate (merge 06aa7879, P4-W2; bench/README.md +14, bench/bench.py +24 / -1, bench/worker.py
+73 / -2):
- Gated tests that read bench/: (a) G4.5 test_g45_clock_scan (ROOTS includes "bench", test_g45_clock_scan.py:12; and
  test_tm1_the_build_modules_are_among_the_scanned_files requires worker.py, bench.py); (b) the GS1 child
  (tests/contract/gpu/_gs1_child.py:50-51) loads bench/release.py `draw_points`; release.py is NOT changed after 5d05285c.
  No harness test imports bench (test_g06_locks.py only writes the word into a lock log).
- Clock scan at HEAD, re-applied independently (scratch clockscan.py: the frozen `_g45lib.scan_tree` on src/parcels/gpu,
  src/parcels/kelp, bench at 1c732215, CUDA_VISIBLE_DEVICES="", no pytest, no launch): 36 files (bench.py, release.py,
  worker.py among them), 0 findings; a planted `time.time() - t0` is reported ("difference of two wall-clock values"). The
  wyatt_gpu code times with `time.perf_counter` only. Agrees with the P4-W2 report (:29, "gpu clock scan 6/6", a run outside
  check.py; there is no gpu results record after seq 75).
- harness seq 84 / 85 at 40a911ab (P4-W2 worktree, fork_origin the worktree's src, canonical, clean): 72/72; harness (G0.x)
  does not read bench/.
- Is a gpu re-run needed? No for the gate: the only gate-read effect of the change is the clock scan, which passes at HEAD,
  and nothing in src/, tests/ or the contracts changed. The gate files certify 5d05285c; the Phase 4 head 1c732215 is
  code-identical apart from bench/. The gate summary should say "gates at 5d05285c; HEAD differs by bench/ (P4-W2), clock
  scan re-checked" so that the head named for the phase is not mistaken for the evidence head. A `check.py gates P4` at
  1c732215 would find no evidence (other commit) and re-run the gpu suite (~14 min).

Issue:
- I7-1 (minor): check.py counts an `xfail` outcome as a pass for P gates (tests/check.py:616). No xfail is in the frozen tests;
  a later frozen test with a non-strict xfail would pass its gate while failing. Recommend treating xfail as a failure (or
  allowing only strict xfail) in the next infrastructure round.

## Item 8. Report gates G4.6 / G4.7 (session 2)

Inputs: orchestra/perf/P4-G4.6-bench-case1.md / .json, orchestra/perf/P4-G4.6/*.json (19 files: fork_gpu, fork_cpu x 5 N,
parcels_stock / kelp at 1k and 100k, wyatt_gpu x 5 N), P4-G4.6-benchmark.png (not viewed; caption read),
P4-G4.7-stress.md / .json, P0-G0.3-cpu-baselines.md, task reports P4-P1, P4-P1b, P4-P1c. Contract: tolerances.yaml P4.G4.6 /
P4.G4.7 report_contents (:2051-2083), MERGE_SPEC BR1-BR6 (:2841-2846), AS6 (:2583), BH6 (:2863), BH7, SB1 (:2880).

Code head of the perf runs: fork commit 08b282fb (dirty false), `git diff --stat 5d05285c 08b282fb -- src tests bench tools
pixi.lock pyproject.toml` empty, so the G4.6 / G4.7 numbers are of the gated code. Wyatt runs (P4-P1b) at main 70ad64a6
(after the wyatt_gpu adapter merge; the fork_gpu column of 7.2 is the 08b282fb run).

G4.6 completeness against P4.G4.6 report_contents / BR1-BR5:
- BR1 case and evidence: present (case 1, ladder 1k-2M, report + summary JSON + one JSON per run, machine lock exclusive
  then gpu lock).
- BR2 contenders: fork_gpu, fork_cpu at all five N; stock (1 core) and KELP (all cores) at 1k and 100k only, per OPEN-65 (a);
  Wyatt as section 7 after the human's environment approval (D-153).
- BR3 fields: present in the fork_gpu JSONs (import_s, setup_split_s, jit_s, first record, execute_s, output_s,
  ns_per_particle_step, peak RSS, ledger / device-wide peaks, kernel per-step median / p95, copy stream, prefetch,
  listed_not_evaluated_fraction 0.0), table filled for 1M, "see JSON" for 2M (acceptable). MISSING: JIT "cold and warm
  (separate processes, SU1)" and "startup cold / warm" (report_contents) for fork_gpu: every fork_gpu run used the shared
  cache (`jit_cache.mode default`, NUMBA_CACHE_DIR .../.numba_cache, after a 1k warm-up), so the reported jit_s are warm
  figures (`_kelp_step_kernel:run_path_f32` 0.022 s at 1M, fork_gpu_1000000.json); the cold figure exists only in the G4.5 gate
  test (gpu seq 75: cold 19.3 s, warm 0.46 s, item 3) and is not quoted. -> I8-2.
- Crossover N: 1,000 against fork_cpu and KELP (smallest ladder N); correctly flagged as fixed-cost dominated at 1k.
- BR4 environment block: present (CPU, GPU RTX 2060 6,442,450,944 B, driver 621.40, CUDA driver API 13.5 / runtime 12.9,
  numba 0.68.1, numba-cuda 0.30.4, numpy 2.5.4, nvidia wheel versions, fork commit / dirty, MemTotal / SwapTotal, clock
  perf_counter, locks). Model IDs: `environment.agents[*].model_id` null for every BUILD task, `model_class` (sonnet / opus)
  recorded. BR4 asks model IDs "from the task reports and STATUS"; neither records a full id, so the report states the gap
  honestly (P4-P1 report gap 3). -> part of I8-2.
- BR5 accuracy line: quoted from gpu seq 75 (main h max 3.95e-10 m, 8998 / 9000 bit-identical; edge_surface v max 6.22e-15;
  edge_bottom 0), with the R-010 / R-011 statement. Matches item 1.

The clock mix (perf_counter vs G0.3 time.time, N9-2):
- All P4-G4.6 durations are perf_counter (BR3 / TM1; the clock scan covers bench/, item 7). Stock and KELP were re-run at 1k
  and 100k with perf_counter; ratios new / G0.3 0.929-0.975 are reported as run-to-run drift plus clock, not as a clock
  correction (section 1, :34-35), which is the honest reading with one run per point.
- The speedup panel and the crossover use only P4-G4.6 (perf_counter) values (figure caption :117-123); the G0.3
  baselines appear only as faint dashed lines labelled time.time (N9-2). No mixed-clock ratio is reported. No issue.

Bench case 1 = 30 distinct trajectories (no diffusion, N particles round robin on 30 points; bench/release.py:2, :18-35,
"N particles assigned round-robin to the 30 points", 300 m, all released at t = 0; P4-P1 report conductor note :31-37):
- Every particle shares its start point, deterministic RK4 step and forcing with N/30 others, so the run is 30 trajectories
  repeated. It is the contract case (BR1, D-021) and the same for every contender and for G0.3, so the RELATIVE numbers
  (crossover, speedups) are like for like.
- Effect on the GPU numbers: the whole set touches the stencils of only 30 positions per step, so the forcing / mesh reads
  are almost all cache hits (RTX 2060 L2 3 MB vs a 117.5 MB record), the element search follows the same branch for every
  thread, and divergence is nil. The absolute fork_gpu figures (175 ns / particle-step at 1M-2M, 216 at 10 M, 155.4 s per
  simulated day for 10 M) are therefore best-case figures; a spread-out release (Phase 5 rates, D-152) touches thousands of
  cells per step and will be slower by an unmeasured factor. The CPU contenders profit from the same locality too, by an
  unmeasured amount, so the GPU / CPU speedups (13-22x) may also be optimistic; only a spread release can tell.
- Effect on G4.7: VRAM (plan = ledger 1,080,713,468 B, 108 B per particle) does not depend on positions, so the memory
  result stands. The output size does: 141,380,518 B for 10 M x 13 output steps = 1.09 B per particle per output step
  (P4-G4.7-stress.json output_bytes) against AS6's estimate of about 30 B before compression (MERGE_SPEC :2583, "about 4 GB").
  Parquet's dictionary / run-length encoding collapses the 30 repeated rows; a realistic release would write about 25-30x
  more bytes (about 4 GB), and output_s (33.7 s) would grow with it. AS6 asks for "compressed and the uncompressed estimate";
  only the compressed figure is given, so the report reads as if the AS6 estimate were 27x too pessimistic.
- Neither gate report states this (P4-G4.6-bench-case1.md, P4-G4.7-stress.md); it is only in the P4-P1 task report's
  conductor note, "flagged to the human". -> I8-1, MAJOR: the report gates are judged by the human on these two files, and both
  headline figures (GPU throughput, output bytes per particle) are materially optimistic without the caveat. The gate is not
  failed by it (kind R, BR1 defines this case), but the caveat should be added to both reports before the human's judgement,
  and Phase 5's benchmarks should use a spread release (the D-152 October month with daily releases does).

G4.7 completeness against P4.G4.7 report_contents / AS6 / BR6:
- Present: scenario (10 M, capacity 12,500,000, 2 days, 13 outputs), status ok, n_alive 10,000,000; plan and depth (12.5 M,
  depth 4, source environment); plan total 1,080,713,468 B = ledger peak, ledger by tag; device-wide peak - baseline
  1,101,004,800 B; bytes per particle planned / measured 108 B "against 140 / 150: within"; time per simulated day 155.4 s
  (execute / 2; loop 145.3 s); kernel per step median / p95 / max 1.448 / 1.705 / 1.786 s; PrefetchStats (late 0, cold 2,
  waits, pinned); output bytes (compressed); host peak RSS 6.21 GB; batching "no batching (single run)"; the AS6 precheck
  (disk 922 GB, RAM 10 GB + 8 GiB swap, 172 B / particle host slope).
- MISSING (P4-P1 report gap 3; the report says "conductor to take from `plan`", not done since): (a) the dry plans with T and
  T + S (BR6, BH6; also the G4.4 report's); (b) the byte table with the reservations (BR6, BH7: 47 B per slot + output_staging
  68 + biology 24 = 139 B against 140 / 150; the report gives only "within"); (c) SB1 per-step host time outside kernels,
  given only as a derived 81.6 s (execute_loop - kernel total); (d) the uncompressed output estimate (AS6); (e) AS6's test
  idea, a dry `plan_device_memory` for 12.5 M on Peru matching the report's plan. Batching wording is "no batching" rather than
  AS6's "not needed". -> I8-3.

Wyatt Sieminski section (P4-G4.6-bench-case1.md :125-185):
- Stated as not gated: the section title "comparison candidate, not gated", 7.4 last bullet "Comparison only: these numbers
  never gate anything (WF3, BR2)". BR2's label holds.
- Stated as not like for like: 7.4 (stock AdvectionRK4_3D as eager torch ops, no fused kernel; float32 output; fixed overhead
  at 1k) and the conductor note (:180-185: different schemes, R-010 / R-011; flat ~50 s execute from 1k to 100k = per-step
  overhead). The R-010 figure (0.0710 % faster) is in section 5. Adequate.
- Notes: wyatt_gpu runs the same 30-trajectory case (I8-1 applies to it as well); its env runs third-party code outside
  the repo (item 10); 2M ran only after the 1M reserved VRAM 2.645 GB <= 4.5 GB check (D-147 (4)), as approved.

Issues:
- I8-1 (MAJOR, report content, not a gate failure): bench case 1 is 30 identical-trajectory groups; the absolute GPU
  throughput (G4.6) and the G4.7 output bytes per particle (1.09 B vs AS6 ~30 B) are best-case figures, and neither gate report
  says so. Fix: a caveat paragraph in both reports (and the uncompressed output estimate) before the human judges G4.6 /
  G4.7; Phase 5: benchmark with a spread release.
- I8-2 (minor): G4.6 lacks fork_gpu cold-cache JIT / startup (BR3, SU1; all runs warm-cache) and agent model IDs (BR4; only
  model_class).
- I8-3 (minor): G4.7 lacks the BH6 dry plans with T and T + S, the BH7 reservation byte table, a measured SB1 per-step host
  time, the uncompressed output estimate and the AS6 dry-plan cross-check.

## Item 9. Float64 leaks, GPU-only and long-horizon behaviour; Phase 5 notes (session 2)

Float32 on the device path (complements item 1's PTX / IR findings):
- Device SoA (src/parcels/gpu/cuda/_devrun.py:26-28): particle_id int64, lon / lat / z float64, kelp_status / failure_reason
  int8, slot_state uint8, elem int32, state int32 = 43 B (DS1); launch list int32 (:65). No float32 column. Diagnostics must
  be float64 device arrays (:309).
- Ring slots: u, v float32 (the stored values, RT1 / B3), w float64 (:194-196); FILE W staging float32 (:199), widened on the
  device; load_record refuses a non-float32 host array (:204-206). Host staging buffers float32, pinned or pageable
  (src/parcels/gpu/device/_device.py:459, :465). All as the contract allows (RT1, B3, K2, M3).
- Step kernel run-path signature: six float32 record arrays, everything else float64 (_kernels.py:1162-1173; item 1: in
  the PTX only loads and `cvt.f64.f32`). No float32 arithmetic and no float64 -> float32 narrowing found on the step path.
- "Float64 leak" in the other direction (float64 where the contract wants the stored float32): none; record_upload compares
  u, v, w bitwise (seq 75, item 1).
- Integer widths to watch: elem int32 (mesh elements < 2^31) and the launch list int32 (capacity < 2^31): far above Peru and
  the 12.5 M stress capacity.

VRAM headroom (RTX 2060, 6,442,450,944 B; P4-smoke / STATUS:839: CC 7.5, watchdog enabled, FP32 / FP64 ratio 32):
- 2 M (GS1, capacity 2.5 M, depth 4): ledger = plan 610,713,468 B; device-wide peak - baseline 637,534,208 B (seq 75, G4.4).
- 10 M (G4.7, capacity 12.5 M): plan = ledger 1,080,713,468 B (108 B per particle of the 10 M); device-wide peak - baseline
  1,101,004,800 B; baseline free 5,342,494,720 B (about 1.1 GB already used by Windows / WSL2 before the run). So at 10 M
  the card is about 35 % used and 4.24 GB stayed free.
- Bound under B6 (BUDGET_BYTES 4.5e9): (4.5e9 - 470,159,040 ring - 23,054,428 static) / 47 B per slot = about 85 M slots
  without the BH7 reservations, about 28.8 M with them (139 B per slot). Free memory on WSL2 depends on what Windows runs;
  AS3's plan checks device_free at plan time only.
- The memory figures do not depend on particle positions, so I8-1 does not affect them.

WSL2 / driver specifics:
- Wall clock steps back (N9-2): handled by TM1 (perf_counter / CUDA events) and the G4.5 clock scan (item 7).
- WDDM watchdog (TDR, about 2 s on Windows) is enabled on this card: a single kernel launch longer than that resets the
  driver. LT2 chunks step launches at MAX_CHUNK = 262,144 threads (src/parcels/gpu/device/_device.py:299); the longest timed
  launch at 2 M was 0.128 s (seq 75, G4.5 < 0.5 s gate). At 10 M the 1.45 s per step is the sum of about 38 chunked
  launches. BUT GS1 uses bench case 1's 30-point round-robin release (MERGE_SPEC GS1, item 6), so G4.5's launch time was also
  measured on the cache-friendly 30-trajectory pattern (I8-1); the 4x margin to 0.5 s and the margin to TDR are not shown
  for a spread release. -> I9-1.
- Driver: 621.40 in every Phase 4 perf / smoke record (DECISIONS.md:1649, P4-smoke-gpu.md:19); STATUS.md:5 still says
  621.24 (stale, noted by P4-W1 :27). The results records of the gate (seq 75) carry no driver / GPU / CUDA field (item 7),
  so the evidence cannot show which driver ran the gate. Recommend recording them in check.py's results for gpu suites.
- Pinned host memory (2 x 2 float32 staging buffers, about 116 MB) works under WSL2 (prefetch pinned true at 1 M and 10 M).

What would only fail on real data, long horizons or another GPU (Phase 5 notes):
1. Spread releases (I8-1, I9-1): GPU throughput, launch times vs 0.5 s / TDR, output bytes (AS6 ~30 B per particle per
   output step, about 4 GB at 10 M x 13 outputs) and output_s. All Phase 4 GPU performance figures are on 30 trajectories.
2. Long horizons (D-152: ~100-day soak on looped October forcing): the time blend and record ring across the forcing wrap
   (Phase 4 ran W10 only, 11 records, no wrap); restart across the wrap (RR / CR rows were tested within W10); repeated
   release / retirement churn (GS1 has one deletion wave; slot reuse over many cycles, FREE / RETIRED accounting and
   ledger stability are untested); device memory stability over thousands of steps (device_wide drift vs ledger, I5-2);
   prefetch late_count under sustained disk load; one row group per write (O1) at 10 M rows each (writer memory, I3-1);
   host RSS growth (G4.7 peak 6.21 GB of 10 GB RAM at 10 M).
3. The context repairs (item 2) only matter in a process that closes and reopens CUDA; a long soak in one process does not
   exercise them, but `_RETIRED` ObjectCodes and the gc sweep run at every reset (I2-1, I2-2).
4. Another GPU: the bit-identity (G4.1 per_step) rests on explicit `_rn` helpers, no fma in the PTX (FK9) and libdevice
   cos (FK8). PTX for CC 7.5 is JIT-compiled by the driver for other architectures; `.rn` instructions are not contracted
   by ptxas, so bit-identity should carry over, but only a run on a second GPU (or a newer driver) can show it. FP64
   throughput differs by up to 64x across GPUs (1/32 here, 1/64 on recent consumer cards, 1/2 on data-centre cards), so the
   GPU numbers do not transfer. A numba-cuda / cuda-core update can silently disable the context repairs (I2-1).
5. Other regions / months: the record size scales with the domain (117.5 MB per Peru record); a larger domain lowers the
   capacity bound above and may push AS2's depth rule to 3 or to refusal; FILE W (w_source FILE) is tested on the device
   twins and record_upload but no long FILE-W run was made.
6. Keep n_bit_identical (8998 / 9000 at day 10) as a tracked regression figure (I1-2).

Issue:
- I9-1 (minor): the G4.5 launch-time gate (longest launch 0.128 s < 0.5 s) and the TDR margin were measured on GS1's
  30-point round-robin release (the same cache-friendly pattern as I8-1); no evidence for spread releases. Phase 5: repeat
  LT1 / TM3 with a spread release; record driver / GPU in the gpu results.

## Item 10. Process deviations, judged not fixed (session 2)

- Unattended run (D-132, 2026-11-30): the merges made under it (2da65db6 P4-I1b, 04caeea8 P4-B2a + B2a2, a5289c55 P4-I1c,
  7f483a9e / bc42f74d P4-B2b, 34cc7f68 P4-B2c + B2c2 + B2c3, 1b5c6063 P4-B3 + B3b) change 0 files under tests/,
  orchestra/contracts/ or orchestra/bin/ (`git diff --name-only <m>^1 <m>`), as D-132 required ("no edits to frozen tests
  or contract numbers"). Each merge had a recorded merge check (D-133, D-139, D-141), failures were raised as OPEN-75..81
  instead of being fixed in tests, no VERIFY or gate ran unattended, and the human ratified D-132..D-141 (D-142). B2b's merge
  was held for the context cascade (D-134) until P4-I1c; B2c / B2c2 were held after two segfaulting runs (seq 65, 66, D-136 /
  D-138) until B2c3's root-cause fix (D-139). Judged: followed, not a defect.
- Agents at turn limits, reports reconstructed or handed back early: P4-B2 (no report, D-130), P4-B2a (D-131), P4-B2c (stop
  note, D-135), P4-B2c2 (returned without a valid full run, D-136), P4-T4b and P4-T4c (reports RECONSTRUCTED by the conductor:
  P4-T4b-test-engineer.md:6-10, P4-T4c-test-engineer.md:5), P4-P1 (hit its limit once and resumed itself, P4-P1 report :3).
  Effect: for those tasks the written record is the conductor's, not the agent's; this audit relied on results records
  (seq numbers) and git, not on those reports, for every claim used. The splitting (D-130) and continuations kept each merge
  behind a full gpu run. -> I10-1 (minor).
- P4-B2d's merge held for a re-freeze (D-144 (3)): correct order: the test change OPEN-77 (a) was frozen in 48bddf92 before
  the code that needs it merged (14548697), so no merged state had the code contradicting a frozen test. Not a defect.
- Hand-edited manifest lines (P4-T5c, ff7a3e38): the hashes are correct and a later regular freeze (5d05285c) and
  `verify_manifests.py check` agree (item 4); the cause (the freeze tool acts on the main checkout from a worktree, D-148) is
  recorded. Covered by I4-1.
- Co-Authored-By trailers: 40 of 155 commits gate-P3..HEAD carry a `Co-Authored-By` trailer, contrary to CLAUDE.md:9
  ("Avoid adding co-authorship trailers for LLM agents to commits"), among them 9 conductor merge commits (e.g. 2da65db6,
  34cc7f68, 1b5c6063, 14548697, 2a7fc5a9) and the human-session commit 0f79d9b6. The last one is 2a7fc5a9; none from 06aa7879
  on (D-155). History should not be rewritten for it. -> I10-2 (minor).
- WF3 environment outside the repo running third-party code (D-153, human-approved): /home/danliba/parcels-wyatt (Wyatt's fork
  at bc714add) and /home/danliba/parcels-wyatt-env (its own pixi env, torch 2.14.1+cu126 from the wheel index); our
  pixi.toml / pixi.lock / INFRA untouched (WF1). The bench adapter runs the fork from source via PYTHONPATH under the machine
  and gpu locks, as the same user, so the third-party code has the user's full file access (including this repo and
  ~/data/golden). bench/bench.py `thread_env` copies the whole parent environment for wyatt_gpu and only replaces PYTHONPATH
  (and sets ORCHESTRA_GPU_LOCK), so the worker also inherits PATH and CONDA_PREFIX of the default env (orchestra/bin/run
  exports them); harmless in the recorded runs (torch, CUDA available, output as stock at float32 precision) but not an
  isolated environment. -> I10-3 (minor).
- The perf-runner's driver script outside the repo (P4-P1b): /home/danliba/bench-runs/P4-P1b/driver.sh and driver.log, not
  versioned; the exact command sequence of the Wyatt runs is reproducible only from that file and the per-run JSONs. The
  agent gave the reason (the guard blocked command lines naming repo paths); this audit met the same guard behaviour (it
  refuses read-only commands whose heredoc text names bench/ or src/ paths), so the guard pushes agents to unversioned scripts
  outside the repo. -> part of I10-3.
- Not a deviation, noted: STATUS.md:5 still names driver 621.24; every Phase 4 record shows 621.40 (item 9).

Issues:
- I10-1 (minor): seven task records are conductor reconstructions or stop notes (P4-B2, B2a, B2c, B2c2, T4b, T4c; P4-P1
  resumed); claims in them were not used without results / git evidence.
- I10-2 (minor): 40 commits since gate-P3 carry Co-Authored-By trailers against CLAUDE.md:9 (stopped by D-155).
- I10-3 (minor): out-of-repo execution: the WF3 env (third-party code with full user access; worker inherits the default
  env's PATH / CONDA_PREFIX) and the unversioned P4-P1b driver.sh; the guard's over-blocking encourages such scripts.
  Recommend versioning perf driver scripts under orchestra/perf/ and a minimal environment for the wyatt_gpu worker.

## Verdict (session 2): PASS-WITH-ISSUES

Gates P4a (G0.1b, G0.6b, G0.1c, G2.1b, G2.3b, G3.1a, G3.3a) and P4 (G4.1-G4.5) pass on clean, complete, canonical evidence at
5d05285c (gpu seq 75, harness 76, kelpstep 77, runloop 78; all expected ids, no override, no selection; item 7); the later
head 1c732215 differs only by orchestra/ and the bench/ adapter, which no gated check is affected by (clock scan re-checked
at HEAD). Manifests are OK, no tolerance number or gate changed outside approved decisions (item 6), and no frozen-test
change loosened a check without an approved contract change (item 4). The device numerics meet the contract (G4.1 day 10:
8998 / 9000 bit-identical, h max 3.95e-10 m; per_step 9000 / 9000 bit-identical; item 1).

No blocker. One major issue, in the report gates' content, not in a pass / fail gate:
- I8-1 (MAJOR): bench case 1 is 30 identical-trajectory groups, so the absolute GPU throughput (G4.6) and the G4.7 output bytes
  (1.09 B vs AS6's ~30 B per particle per output step) are best-case figures, and neither report says so. Before the human
  judges G4.6 / G4.7: add the caveat (and the uncompressed output estimate) to both reports. The same pattern underlies G4.5's
  launch-time margin (I9-1).

Before or at the Phase 4 sign-off (recommended, not blocking): complete the G4.7 / G4.6 fields (I8-2, I8-3); put the
unratified decisions on the ratification list, D-120 (1) as an expected-value change (I6-1). The minor issues of items 1-5
(I1-1, I2-1, I2-2, I5-2 in particular) and items 7-10 are Phase 5 or infrastructure follow-ups; item 9 lists the Phase 5 notes
(spread releases, forcing wrap and churn over a ~100-day soak, a second GPU, driver / GPU in the results records).

---

## Issues (all items)

| Id | Severity | Summary | Evidence |
|---|---|---|---|
| I1-1 | minor | fastmath=True on float64 kernels invisible to the IR scan and to the twin PTX (hard-coded fastmath=False); only the source scan guards | scratch mut_ir.py; src/parcels/gpu/cuda/_kernels.py:1213; tests/contract/gpu/_g43lib.py:149-167; MERGE_SPEC FK11 (2) note (D-143 (2)) |
| I1-2 | minor | day-10 thresholds ~1e9 x above the achieved 3.9e-10 m; bit-identical count not gated (contract observation) | gpu seq 75 test_g41_trajectory day10; tolerances.yaml:1341-1360 |
| I2-1 | minor | context repairs use private numba-cuda 0.30.4 / cuda-core 1.2.2 internals behind silent guards; pixi.toml pins numba-cuda >=0.30 only | src/parcels/gpu/cuda/_context.py:36-51, 82-92, 104-108, 161-174, 182-185; pixi.toml:72; pixi.lock:432, 437 |
| I2-2 | minor | the global Context.reset hook retires the deallocation queues of a live context on a direct `current_context().reset()`: later frees dropped silently (memory leak) | _context.py:126-141, 78-93; numba_cuda driver.py:567-574, 1079-1093 |
| I2-3 | minor | gpu suite order independence shown only for the canonical order | gpu seq 67, 68, 73, 74, 75 (canonical, k none) vs seq 63, 65, 66 |
| I3-1 | minor | O1 fix changes stock Parcels' row-group layout for writes > 1 Mi rows; not named in a decision, untested on the stock path | src/parcels/_core/particlefile.py:207-212; D-140 (1); MERGE_SPEC O1 :2078 |
| I4-1 | minor | post-freeze test changes not stub-run; two manifest lines hand-edited (hashes verified) | orchestra/reports/P4-T5b-test-engineer.md:32; ff7a3e38 |
| I5-1 | minor | = I4-1 for item 5 | as I4-1 |
| I5-2 | minor | no gated check that all device allocations are ledgered | _ledger.py:52; gpu seq 75 device_wide extras; tolerances.yaml P4.G4.4 device_wide (reported) |
| I6-1 | minor | Phase 4 conductor / architect decisions with contract or frozen-test effect not ratified; D-120 (1) (RT8 +1 record on the GPU) is an expected-value change labelled D-054 | DECISIONS.md D-106, D-112..D-115, D-119, D-120 (:1851-1868), D-128 (:2083), D-143 (2)-(4), D-144, D-151; ratifications only D-101, D-126, D-142 |
| I7-1 | minor | check.py counts an `xfail` outcome as a pass for P gates; no xfail in the frozen tests today | tests/check.py:616; grep of tests/contract (no xfail marker) |
| I8-1 | MAJOR | bench case 1 = 30 identical-trajectory groups: absolute GPU throughput and G4.7 output bytes (1.09 B vs AS6 ~30 B per particle per output step) are best-case; neither gate report says so | bench/release.py:2, :18-35; P4-G4.7-stress.json output_bytes 141,380,518 / (10 M x 13); MERGE_SPEC AS6 :2583; P4-P1 report :31-37 |
| I8-2 | minor | G4.6: no fork_gpu cold-cache JIT / startup (all runs warm, jit_s kelp step 0.022 s); model IDs null | orchestra/perf/P4-G4.6/fork_gpu_1000000.json jit_cache, jit_s, environment.agents; MERGE_SPEC BR3, BR4 :2843-2844 |
| I8-3 | minor | G4.7: BH6 dry plans (T, T + S), BH7 reservation table, measured SB1 host time, uncompressed output estimate and the AS6 dry-plan check missing | P4-G4.7-stress.md :42-44; MERGE_SPEC BR6 :2846, AS6 :2583, BH6 :2863 |
| I9-1 | minor | G4.5 launch time (0.128 s < 0.5 s) and the WDDM TDR margin measured only on GS1's 30-point round-robin release; driver / GPU not in the gpu results records | MERGE_SPEC GS1 (D-143 (1)); gpu seq 75 G4.5; src/parcels/gpu/device/_device.py:299; STATUS.md:839 (watchdog enabled) |
| I10-1 | minor | seven task records are conductor reconstructions or stop notes (P4-B2, B2a, B2c, B2c2, T4b, T4c; P4-P1 resumed) | D-130, D-131, D-135, D-136; P4-T4b-test-engineer.md:6-10; P4-T4c-test-engineer.md:5; P4-P1-perf-runner.md:3 |
| I10-2 | minor | 40 commits gate-P3..HEAD carry Co-Authored-By trailers against CLAUDE.md:9 (9 conductor merges, 0f79d9b6); none from 06aa7879 on | `git log gate-P3..HEAD` trailers; D-155 |
| I10-3 | minor | out-of-repo execution: WF3 env runs third-party code with full user access and inherits the default env's PATH / CONDA_PREFIX; P4-P1b driver.sh unversioned; guard over-blocking pushes agents to such scripts | bench/bench.py thread_env (diff 5d05285c..HEAD); /home/danliba/bench-runs/P4-P1b/driver.sh; D-153; P4-P1b report deviations (2) |

Totals: 0 blocker, 1 major (I8-1), 17 minor (16 distinct; I5-1 = I4-1). Verdict: PASS-WITH-ISSUES.
