# P5-AUDIT: Phase 5 audit (gate-auditor)

Sessions: P5-AUD1 (items 1-5), P5-AUD2 (items 6-10). Phase 5 code head: eebdf70c. Repository HEAD at audit start: f3f17662.
Brief: orchestra/briefs/P5-A-gate-auditor.md. Read-only; no suite or benchmark was run by the auditor.

Post-head check: `git diff --stat eebdf70c..HEAD -- src tests bench tools orchestra/contracts orchestra/bin` is empty
(only orchestra/ bookkeeping after eebdf70c).

Verdict: (session 2)

## Issues (running list)

| id | sev | item | summary | evidence |
|---|---|---|---|---|
| A1 | minor | 1 | BC13 (7) (BC8 ladder months + layout (b) 1M probe "after each accepted change") was not run after PW5 nor after PW10; collapsed into one final re-run (P5-P4) at eebdf70c with no decision recorded. Report-only figures, no gate affected. | MERGE_SPEC.md:3781 BC13 (7); STATUS.md:2486 ("not yet run for PW5"); no ladder section after PW5/PW10 in orchestra/perf/P5-G5.6-bench-case2.md (sections 1-12, re-check, PW10 pair only) |
| A2 | minor | 1 | The reader fix (a99f3811, RT4 one long-lived reader per set) changes the GPU run path's threading but had no D-196 identity run of its own, although D-212 lists "D-196 identity unchanged (result-neutral)" as acceptance; covered only transitively (bl_identity on e8821c1b, which contains a99f3811 and f5d23bbf; P5a G4.2b / P4 G4.2 at f5d23bbf). Its speed effect was never isolated: PW10's pair (B c24cfb8c, C 35518f91) predates it, the BL pair's B (gates-f5d23bbf) already contains it. | DECISIONS.md:3376-3387 (D-212); /home/danliba/bench-runs/identity_ref/ (no reader-fix candidate dir); orchestra/perf/P5-P3a-bl-identity-soak.md:144-147 |
| A3 | minor | 1 | e628a3cb (P5-B6b, inside the BL merge) is a host-time change of the plain GPU sync used with the lifetime OFF too (_finish_plain_call: id -> row map instead of a scan over all rows; _conversion np.where removed), i.e. PW9-type work (PW9 moved to Phase 5b, D-217) merged under the BL feature. Result-neutral by bl_identity (lifetime off) and G4.2d; the BL BC13 pair (informational) shows no slowdown. | src/parcels/kelp/run/_run.py:1383-1410 (e628a3cb hunk); src/parcels/kelp/_conversion.py:291-292 |
| A4 | minor | 1 | The BL BC13 pair uses metric ns_per_particle_step_loop, while the PW5 / PW10 pairs and the BC8 re-check use ns_per_particle_step_released (worker.per_day[0]); not on the same basis (BL 1M 204-210 ns vs PW10 C 227 ns). Informational only (OPEN-113 (a)). | orchestra/perf/P5-P3a-bl-identity-soak.md:147; orchestra/perf/P5-G5.6-bench-case2.md:436 |
| A5 | minor | 1 | PW8: the PW5 pair table is not in G5.6's markdown (in P5-P2a-pw5-pair.md and key `pw5_pair` of P5-G5.6-bench-case2.json; the perf-runner had no Edit tool). PW8 says "appended to G5.6". | orchestra/perf/P5-P2a-pw5-pair.md:3-5 |
| A6 | minor | 2 | G4.2d gpu_identity runs BL-A, B, D, E only; MERGE_SPEC BL10's test column lists BL-A..F "(CPU and GPU)". BL-C (K_T = 1, retired in its release step) and BL-F (the set empties; BL5's GPU-only "empty-set test reads rows - retired-not-yet-removed") are never compared X_gpu vs Y_gpu. The approved tolerance entry names the four, so this is a contract-internal inconsistency, not a loosening; but the one BL5 line that exists only on the GPU plain path (loop stop on an emptied set) has no GPU test. | tests/contract/stream/test_g42d_builtin_lifetime_gpu.py:40; orchestra/contracts/tolerances.yaml:4295-4303; MERGE_SPEC.md:4453 (BL10 test column), 4448 (BL5 empty-set sentence) |
| A7 | minor | 2 | The P5-B6b caveat (after remove_indices at a retirement, if ACTIVE slots remain, `_row_slots` rebuilds its cache in O(rows) at the execute return) is "noted for the architect / audit" only: not in RISKS.md, no OPEN item. Auditor's reading: it happens once per execute call at HD2 (vi), inside SB1 exception (i), so not a contract breach; but G4.2d host_work cannot see it (its 10 active particles all retire, so `_finish_plain_call` returns early) and every production day (daily cohorts, 100-day lifetime) takes this path. | orchestra/reports/P5-B6-integration-engineer.md:25-27; MERGE_SPEC.md:3436 (SB1 (i)); src/parcels/kelp/run/_run.py:1393-1410 |
| A8 | major | 3 | SK4 (P5.G5.4 host_rss_drift, D-190 rule) does not discriminate: unchanged code fails it (no-fix control 0000000299: 121.4 MB > 100 MB; pre-B4 main 108.6 MB on 2026-12-04; control ctl2 ~+95 MB), the growth is bimodal (slow 0.1-0.7, fast 2.9-4.8 MB/day) in both arms, and its cause (pages of two ~860 MB anonymous mappings becoming resident, owner unidentified) is open; the tracemalloc soak is deferred to Phase 5b (D-223). The reader-fix acceptance "5/5 vs control 4/5" therefore shows the fix adds no growth, not that SK4 measures leaks; G5.4's PASS at eebdf70c (stream 0000000341: max 24.5 MB, slope 0.57 MB/day) is one draw. Disclosed (D-219 (4), D-223), not hidden; but a real leak below ~100 MB / 22 days, and the long-horizon (100-day) behaviour of the 860 MB mappings, are not covered by any gate. | DECISIONS.md:3442-3449 (D-219 (4)), 3471-3476 (D-223); STATUS.md 2026-12-11 23:00, 23:10, 2026-12-12 00:20, 04:20; orchestra/reports/P5-B4-integration-engineer.md:61-67; ~/.orchestra-results/stream/0000000341 (record_property l. 2165-2206) |
| A9 | minor | 3 | The SK4 open item is recorded only in DECISIONS (D-219 (4), D-223) and STATUS; RISKS.md R-012 (G5.4 headroom thin) still reads as of 2026-12-03 and carries none of the Dec 11-12 findings (control failures, bimodal growth, the 860 MB mappings), and there is no OPEN item for it. | orchestra/RISKS.md:16 (R-012) |
| A10 | minor | 4 | D-219 (1) (G4.3 scan name resolution) and D-219 (2) (G3.1b warning equality) are human decisions applied to frozen tests but are not written into the contract (`grep D-219` in MERGE_SPEC.md / tolerances.yaml / gates.yaml: 0 hits). The warning equality is a requirement beyond BL10 (1)-(7) and the CK13 exemption of it (CPU a19b69e7 by P5-T4p, GPU d298e052 by the conductor's T4s ruling) rests on no contract text. Not a loosening against the contract (see item 4), but the gate tests now hold rules the contract does not. | tests/contract/runloop/_bl.py:388-395; test_g31b_builtin_lifetime.py:387; test_g42d_builtin_lifetime_gpu.py:193; DECISIONS.md:3442-3449 |
| A11 | minor | 4 | The SK4 change (D-190) is a real loosening of the frozen check (growth during days 3-10 no longer counts; a 100 MB ramp over days 3-10 passes by design, test_g54 planted case "ramp"), approved by the human as a contract change (OPEN-109 (e); tolerances P5.G5.4 text, abs unchanged). Recorded here because the phase head passes G5.4 only under the new rule: at eebdf70c the old figure, still recorded, is max_rss_drift_bytes = 109,887,488 > 100,000,000 (stream 0000000341 l. 2205). | DECISIONS.md:3144-3153; tests/contract/stream/test_g54_looped_run.py (diff 2f66d419); stream/0000000341 |
| A12 | minor | 5 | P5a G4.4b (PW5 table_identity) compares a device function with itself: the table builders `_pw5_node_kernel` / `_pw5_elem_kernel` and the oracle `_pw5_check_kernel` all call the same `_node_sc` / `_elem_geom` (src/parcels/gpu/cuda/_nemo.py:298, 729, 852-878), and the oracle `pw5_table_mismatches` is library code written with the change (src/parcels/gpu/cuda/_probes.py:134-169). A table built from a wrong E passes G4.4b; it can fail only if the two kernels compile the same function differently. As named in the approved contract (D-201 / D-202), so not a loosening; PW5's real neutrality evidence is G4.2b (bitwise vs F-G) and the D-196 identity, both passed. | tests/contract/gpu/test_pw5_tables.py:17-22; MERGE_SPEC.md:3962 (PW5 note) |
| A13 | minor | 5 | The warning equality (D-219 (2)) has no liveness assertion: no test checks that the real reference run records the stock ParticleSetWarning that made 14 G3.1b tests fail before T4p. Planted cases prove unequal lists are reported (incl. one side empty), but a capture that records nothing on both sides would pass silently. Low risk today (catch_warnings(record=True) + simplefilter("always"), _bl.py run_plan; the 14 CPU and 2 GPU failures before T4p / T4s show the capture is live at eebdf70c's parent). | tests/contract/runloop/_bl.py:252-276 (run_plan), test_g31b_builtin_lifetime.py:223-235 |

## Checklist

### 1. Performance changes vs PW1-PW10, PW3 (D-196), PW8, BC13

Merged code changes after gate-P4 that touch the GPU / KELP run path (git log gate-P4..eebdf70c -- src bench tools):
P5-B1/B1b (GB5 move, d2db2bd6), P5-B2 (ea6d5aee), PW5 (c24cfb8c), reader fix (a99f3811), PW10 (f5d23bbf), built-in
lifetime (eebdf70c = 51a4ae22 + e628a3cb + lifetime_s stub). B1/B2 precede the BC8 re-check (C = 4e8eb57e) and are not
performance changes. Nothing from PW4, PW6, PW7, PW9 is merged (D-217 moved them to Phase 5b); no PW-row "not allowed"
change found in the diffs read.

| change | BC13 pair | D-196 coastal identity (layout c, 100k, 10 d, vs 4e8eb57e ref) | PW3 gate results |
|---|---|---|---|
| PW5 c24cfb8c (cand 33d7b800) | P5-P2a: 1M 328.03 -> 257.54 ns (C/B 0.785, ν 0.026: gain), 2M 0.775, 100k 1.091 inside ν 0.285 -> BC13 (6) met (orchestra/perf/P5-P2a-pw5-pair.md) | identical (identity_ref/pw5_identity.json, fork_commit 33d7b800, dirty false, 700,000 rows each, verdict "identical") | gates-P4a/P4/P5a-c24cfb8cc8.json PASS; gates-P5-c24cfb8cc8.json G5.7 FAIL by the F-B tests only (D-196 weekend exception, F-B not yet in); G5.7 PASS at every later merge (f5d23bbf, eebdf70c) |
| PW10 f5d23bbf (cand 35518f91) | P5-P2c: 1M 240.74 -> 227.39 (C/B 0.945, ν 0.027: gain 5.5 %), 100k 0.968, 2M 0.952 (ν 0.020) -> met (P5-G5.6-bench-case2.md:434-451) | identical (pw10_identity.json, 35518f91, dirty false) | gates-P4a/P4/P5a/P5-f5d23bbf48.json all PASS; P5b at f5d23bbf: G2.3c PASS (kelpstep 0000000326), G3.1b / G4.2d FAIL as expected before BL (D-203 (ii) requires only G2.3c) |
| built-in lifetime eebdf70c | not judged by BC13 (OPEN-113 (a), v1.79 F6: probe has no lifetime kernel); informational pair P5-P3b/c: 100k -2.34 %, 1M -2.69 %, 2M +0.36 % (ν_B 2.66 %) (P5-P3a report addendum) | lifetime OFF: identical (bl_identity.json, cand e8821c1b, fork_dirty true = lifetime_s stub uncommitted; `git diff e8821c1b eebdf70c -- src bench` = only src/parcels/kelp/run/interfaces.py, the stub). Lifetime ON identity is G3.1b / G4.2d (item 2) | gates-P5b/P5a/P5/P4a/P4-eebdf70ced.json all PASS (P5b 3/3; P5a 9 PASS + G4.2c REPORT; P5 4 PASS + 4 REPORT) |
| reader fix a99f3811 | not a P5-B3 change (D-212: defect fix under CX5 / RT4); no pair | no own run (A2); transitively identical via bl_identity (e8821c1b contains a99f3811) | not run at a99f3811 itself; P4a/P4/P5a/P5 PASS at f5d23bbf (its child, adds only PW10) |

PW8 cumulative factor: P5-P4 (final ladder) report is not present at audit time (orchestra/perf has no P5-P4-final-ladder.md).
Its brief (orchestra/briefs/P5-P4-perf-runner-final-ladder.md:3, 23-24) reads the factor against G5.6 section 4
(276.18 / 253.44 / 251.34 ns, the 425a16e1 early-baseline months), which is BC8 as fixed by the re-check: the re-check
(P5-G5.6-bench-case2.md:417-432) found all three N in band (ν 0.247 / 0.033 / 0.035), so the early baseline stands. The
basis is right; the figure itself is for session 2 to read once P5-P4 is written.

Item 1 result: each merged tuning change has its BC13 pair or the stated reason (BL: OPEN-113 (a)), a D-196 identity
"identical" and its PW3 gate set at the merge commit. Issues A1-A5 (all minor).

### 2. Built-in lifetime bitwise identity (BL1-BL11, K5 (6a), BL10)

What the gate tests compare (tests/contract/runloop/_bl.py, shared by G3.1b and G4.2d):
- `run_problems` (_bl.py:388-429): at every observed boundary `dump_problems` compares every `soa__*` column of every slot,
  Parcels' particle data (all arrays but `age`, order included), `_pos64`, clock and release queue by dtype + shape + bytes
  (_bl.py:343-367, NaN by bit pattern); `rows_problems` compares each call's output file row group by row group, every
  column but `age`, types and row order, bitwise (_bl.py:370-385); the execute return value; the retirement boundary per
  particle_id; the error of an expect_error run; and (D-219) the recorded warning lists (category, text, order).
- The plan (_bl.py:180-193, docstring l. 21-23) adds single-step calls ending at n_del and n_del + 1 for every retirement
  step, each with its own ParticleFile, so the state and the output rows right after each deletion step are observed.
  In BL-A n_del + 1 = 72 d + 144 is 4 h-aligned (rows at the first output time after the deletion are compared); BL-B
  (K_T 145) puts the deletion off the output grid; BL-C retires in the release step.
- Independent of the reference: `expected_retirement_problems` (_bl.py:322-340) checks per particle_id that the slot is
  RETIRED after step r + K_T - 1, with K_T from `first_k` (validated against the contract's KT_TABLE, test l. 237-245);
  it is asserted on Y (the Python LifetimeRef run) and on X (test_g31b l. 274-285; test_g42d l. 104-105).
  `test_retirement_step_short_runs_K_T` (l. 254-270) checks ACTIVE after K_T - 2 and RETIRED plus `len(pset) == 0` after
  K_T - 1. A built-in that deletes one step late in both runs therefore fails.
- K5 (6a) ordering: BL-E has a listed user kernel after the lifetime; X vs Y bitwise in z covers "(6a) behaves as a
  kernel listed right after AdvectionRK4_3D_KELP and before every listed user kernel".
- Restarts: CPU (test_g31b l. 379-398): X resumed vs X unbroken (CK13, warnings not compared, D-219 exemption, a19b69e7)
  and Y resumed vs X resumed; GPU (test_g42d l. 184-195): X resumed vs X unbroken only. Legacy checkpoints: F-C (CPU,
  l. 412-453) and F-G i1 (GPU, test_g42d l. 232) resume bitwise with lifetime_s None (D-209).
- CPU vs GPU: test_cpu_gpu_bookkeeping (l. 109-128) slot_state, particle_id per day boundary and retirement boundaries
  equal (BL6); positions are left to P4.G4.1 as BL10 states.

Evidence at eebdf70c: runloop 0000000340 (187 passed, exitstatus 0, 66 g31b lines, none skipped); stream 0000000341
(183 passed; every G4.2d node passed: gpu_identity[A,B,D,E], bookkeeping, sync_points, host_work, gpu_restart[142,143],
legacy). Before the T4p / T4s warning rules the same candidate failed 14 G3.1b (CPU) and 2 G4.2d (GPU CK13) tests
(STATUS.md 2026-12-11 21:45 .. 2026-12-12 13:15), so the warning comparison is live.

Gaps: A6 (GPU identity without BL-C, BL-F), A7 (BL5 O(rows) cache rebuild when ACTIVE slots remain: unrecorded, not
covered by host_work). The GPU restart test does not compare Y resumed (CPU does); tolerances P5b.G4.2d gpu_restart
asks only CK13 (1)-(4), so no issue beyond noting it.

Item 2 result: bitwise identity with the Python Lifetime kernel is proved on CPU (all seven scenarios) and on GPU for
A, B, D, E, for every SoA column, Parcels arrays, positions, statuses, retirement steps, return values and output rows,
with an independent retirement-step rule that catches a uniformly late deletion. Issues A6, A7 (minor).

### 3. Reader fix (RL1-RL8, RT4, D-213..D-216, D-220, OPEN-118), SK4

Code read at eebdf70c (src/parcels/gpu/device/_device.py, src/parcels/gpu/cuda/_context.py, device/interfaces.py):
- RL1 registry: `_READER_REGISTRY` under `_READER_LOCK`; pruning keeps every entry that is stuck OR whose thread is alive
  (`_join_entries`, `_register_reader`): an entry is dropped only when its thread has actually left. A "registry
  cleared, thread never joined" build would also fail T2 (test_g42e l. 130, 138: no live `parcels-kelp-prefetch` thread
  after the check, read from `threading.enumerate()`, not from the registry).
- RL2 finalizer: `weakref.finalize(self, _finalize_set, self._reader_box)`; the box holds the entry, never the set;
  join bounded by READER_JOIN_TIMEOUT_S = 120.0; on timeout `_mark_stuck` sets the sticky flag and `_emit_error` writes
  one ERROR record and the same text to stderr (E1).
- RL3 `ensure_reader_threads_stopped()`: refuse if stuck; else ask every live entry to leave, one shared 120 s
  deadline, mark stuck and raise. No CUDA import (T4).
- Stop/cancel race: the stop token is honoured only if `stop` is set and the queue is empty (`_reader_loop`);
  `begin_execute` cancels a pending stop under the same lock or starts a new thread when `exited` is set: no lost read,
  no silent exit.
- RL5 refusals: `_refuse_if_stuck()` at `setup_gpu_set` (before the serial number and any allocation) and at
  `begin_execute`.
- RL6 exit handler: registered with `atexit` at the first thread start, i.e. after the set's `weakref.finalize` was
  created, so it runs before finalize's own exit pass (LIFO); joins non-stuck live entries; any stuck entry -> E3 on
  stderr, flush, `os._exit(70)` (also when the stuck thread has left since: OPEN-118 (c)). Reader threads are
  `daemon=True`, so an idle long-lived reader cannot block `threading._shutdown` before atexit runs.
- RL7 wrappers (B5, 44587c44): the diff adds only the `ensure_reader_threads_stopped()` call at the top of both
  `Context.reset` and `Device.reset` wrappers and the W1 paragraph in the docstrings; the retire-on-Device.reset /
  not-on-Context.reset behaviour predates it (P5-B1 AC3). The hook is installed by `ensure_live_context()`, which
  `setup_gpu_set` calls before any reader thread exists, so `numba.cuda.close()` (Device.reset) cannot bypass the
  refusal. T5 checks W1 byte-exact (D-219) and unchanged wrapper behaviour without a reader.
- RL4 closers: T3's AST scan with exactly one exemption, `g42e_child.py::run_stuck` (the close that must be refused),
  accepted by the conductor (STATUS 2026-12-11 18:45).
Can a stuck thread be hidden? Not found: stuck is sticky, refusals read it before any work, exit ends with 70, the
finalizer cannot raise but logs ERROR + stderr. Residual (by contract, not issues): a finalizer may block the thread that
triggers GC for up to 120 s; `os._exit(70)` skips other atexit handlers (open output files are not closed).
Evidence: gpu 0000000344 (271 passed incl. G4.2e T1-T5); gates-P5a-eebdf70ced.json G4.2e PASS.

SK4: fix 4b252892 acceptance 5/5 (stream 298, 300, 302, 304, 306) vs no-fix control 4/5 (299 failed at 121.4 MB),
STATUS 2026-12-12 04:20; earlier fix variants failed 254, 259, 289 (STATUS 2026-12-11, 2026-12-12 00:20). The open
explanation (two ~860 MB anonymous mappings; arenas, threads, pinned / device memory and file mappings ruled out by
P5-B4c) is recorded as open in D-219 (4) and D-223 and the tracemalloc soak deferred to Phase 5b; not in RISKS.md (A9).
Is SK4 sound? As a leak detector, no (A8): it fails on unchanged code and the 5/5-vs-4/5 acceptance cannot tell the two
arms apart; it is sound only as a coarse ceiling. At eebdf70c it passed (0000000341: max drift 24.5 MB from the day
10-12 baseline, slope 0.57 MB/day; the old day-3 figure would be 109.9 MB, see item 4).

Item 3 result: the reader-thread rules RL1-RL7 are implemented as written and tested by T1-T5, and I found no way to
hide a stuck thread. SK4 issues A8 (major: the gate does not discriminate and the cause is open) and A9 (minor).

### 4. Frozen-test changes since 9ad64054

Commits (`git log 9ad64054..eebdf70c -- tests/`): fdbc81ab T4e, 8e7f2fef T4f, af83116b T4g, 2f66d419 T4h, 92bdb157 T4i,
1008fc87 T4j, 14635059 / 905b8db9 (golden F-B), 03bc47f5 T4k, e5da1ba9 T4l, 48e8a5f1 (T4m2, moved off main), fe1fb3b1
T4n, 53215140 T4o, a19b69e7 T4p, 02371d78 T4r, d298e052 T4s. tests/check.py is unchanged. No `skip`, `xfail`,
`importorskip`, `filterwarnings`, `rtol` / `atol` / `allclose` / `approx` was added (grep of the added lines). Expected ids:
only additions, except the SK4 id renamed (old removed, new added, 2f66d419); `p2lib.need` fails, never skips (p2lib.py:51-56).

Changes to tests that existed at the freeze:

| test / helper | before -> after | reason | vs the contract rows cited | plausible wrong impl. that now passes |
|---|---|---|---|---|
| kelpstep/test_g23b l. 73 (fdbc81ab) | `c6.endswith("device=cpu")` -> `"device=cpu" in c6.split()` | D-180 B, D-182 (v1.72 AO2 appends ` output_mode=`) | EQUIVALENT to DM5 as amended (position no longer fixed by contract) | a line with `device=cpu` not last: allowed by AO2 |
| runloop/_forcing.py `fieldset_from_files`, test_g33b (8e7f2fef) | fillna dropped encoding["source"]; now kept; g33b runs on that fieldset; AC12 write-time WARNING test added | D-183, D-185 (AC12 (i) path source) | STRICTER (the identity check now has paths to compare; new WARNING test) | none found |
| stream/test_g54 SK4 + _looplib (2f66d419) | max over d >= 3 of RSS(d) - RSS(3) <= 100 MB -> B = median RSS(10..12); max over d = 10..32 of RSS(d) - B <= 100 MB AND 29 s <= 100 MB; every day 10..32 sampled | D-190 (OPEN-109 (e), human) | LOOSER for growth before day 10 (planted "ramp": 100 MB over days 3-10 passes), STRICTER for a steady rate (planted "rate" 4 MB/day fails by the slope); approved contract change, abs unchanged | a leak that saturates before day 10; at eebdf70c the old figure is 109.9 MB (A11) |
| gpu/_g43lib.py `module_file` (a19b69e7) | find_spec None -> silently skipped (any non-module name under a package); find_spec raising -> crash | D-219 (1) (human) | STRICTER: a name that resolves to nothing now fails loudly; the only new skip is an attribute of a parent that imports fine, whose module is still scanned (self-test l. 131-158) | none found |
| runloop/_bl.py run_plan / run_problems, test_g31b (a19b69e7) | in-process runs under pyproject `filterwarnings = error`: any warning aborted the run (the stock ParticleSetWarning made 14 G3.1b tests fail for every implementation) -> warnings recorded and required equal X vs Y | D-219 (2) (human) | vs the frozen test LOOSER (a warning raised identically by both runs no longer fails); vs BL10 (no warning clause) STRICTER; planted text / category / missing / extra warning cases (test l. 223-235) | a spurious warning emitted by code shared by X and Y |
| CK13 restart compare_warnings=False: CPU test_g31b l. 387 (a19b69e7), GPU test_g42d l. 193 (d298e052) | CPU: was aborted by any warning -> warnings not compared; GPU: before T4p the child results had no warnings key, so nothing was compared; T4p made it compared (2 failures on DeprecationWarnings, stream 0000000330), T4s returned it to not compared | P5-T4p design (CPU), conductor's T4s ruling (GPU), under D-219 | CK13 (1)-(4) has no warning clause: EQUIVALENT to the contract; GPU net EQUIVALENT to the frozen file; CPU LOOSER than the accidental filterwarnings strictness | a resumed run raising a warning the unbroken run does not (e.g. a resume-only WARNING) |
| gpu/_gpulib.release_parent_context, gpu/conftest, stream/conftest, test_g44_soa l. 223, g44a_child l. 86 (53215140) | close without check -> `getattr(di, "ensure_reader_threads_stopped", lambda: None)()` before `numba.cuda.close()` | D-213, D-215 (1) | STRICTER (RL4). The `lambda: None` fallback is dead once the name exists; its removal would still fail T2 / T4 (test_g42e l. 119, 313) | none |
| gpu/test_g42e T5 W1 match (a19b69e7) | whitespace-normalised -> byte-exact | D-219, conductor ruling 2026-12-11 18:45 | STRICTER | none |
| stream/_bllib.run_python_child, test_g42d legacy (02371d78) | + `ensure_live_context()` after each child | D-210, D-211 (context loss of the suite) | EQUIVALENT (no assertion changed) | none |

New test files after the freeze (each failing on the code of its day, item 5): test_pw5_tables.py (T4i), test_g23c
(T4k / T4n), test_g31b, test_g42d, _bl.py, _bllib.py, bl_driver.py, g42d_child.py (T4k, T4l), test_g42e + g42e_child.py
(T4o), the G4.3 scan self-test (T4p).

Did any change loosen a check? Yes, three, each against the frozen test, none against an approved contract row:
(1) SK4 (D-190, approved contract change; A11); (2) G3.1b warnings: from "no warning at all" (an accident of
`filterwarnings = error` that no correct build could pass) to "equal warnings" (D-219 (2), human); (3) the CPU CK13
restart no longer sees warnings (test-engineer / conductor, under D-219; CK13 has no warning clause). None without an
approved decision, so none is major by the brief's rule; A10 records that D-219 is not in the contract text.

Item 4 result: every change traced to a decision; one approved contract loosening (SK4) that the phase head depends on
(A11), D-219 rules missing from the contract (A10). No unapproved loosening.

### 5. Tests can fail and exercise their claims

No scratch mutation run was made: the brief forbids runs while the machine measures (P5-A rules); the evidence below is
the recorded stub failures, failures of real candidates, and the in-file planted-mutant tests that passed at eebdf70c.

Stub-failure records (results files, all "dirty-main" runs of the day's main + the new files):

| gate / tests | failed on the stubs | mode | can fail now (evidence) |
|---|---|---|---|
| P5a G4.4b test_pw5_tables (T4i) | gpu 0000000209: 2 failed, 263 passed | AttributeError (no pw5_table_mismatches); plan lacks pw5.node_sc | static_bytes yes; table_identity weakly (A12) |
| P5b G2.3c (T4k, T4n) | kelpstep 0000000246: 1 failed (speed ratio 1.02 > 0.1), 52 passed | parity tests compare a verbatim copy with the unchanged function, so pass by design (D-207) | planted-mutant / overflow tests (test_the_comparison_sees_planted_differences..., test_the_overflow_comparison_sees_a_planted_difference) passed in 0000000339 |
| P5b G3.1b (T4k) | runloop 0000000228: 57 failed, 0 passed | `unknown key 'lifetime_s'` (C2) at setup | comparator: test_the_comparison_is_not_blind passed in 0000000340 (ulp, retirement boundary, output value, NaN payload, 4 warning plants); on a real build: 14 failures on bl-proof before T4p (STATUS 2026-12-11 23:55) |
| P5b G3.1b / G4.2d legacy (T4l) | runloop 0000000232: 1 failed; stream 0000000234: 1 failed | bitwise part passes, fails at the lifetime_s field (by design: the old checkpoint must resume as before) | the bitwise part is the F-C / F-G comparison already used by P4 gates |
| P5b G4.2d (T4k) | 9/9 failed by unknown key (P5-T4k report l. 15; the 10 with legacy in stream 0000000253, 0000000310, 0000000311) | setup | host_work failed on a real build (0000000278, 222 calls >= 1e6, fixed by e628a3cb, 0000000279); CK13 warnings failed on a real build (0000000330) |
| P5a G4.2e T1-T5 (T4o) | gpu 0000000263 (T2, T3, T4: 3 failed), 0000000267 (T1, T5: 2 failed) | AttributeError / wrapper placement; the stub tree's T1 child showed the reader alive after gc (no join) | T2 reads `threading.enumerate()`, so a "registry cleared, thread not joined" build fails |
| G4.3 scan self-test (T4p) | first assertion fails on the old lib (P5-T4p report l. 14) | ModuleNotFoundError from find_spec | passed in gpu 0000000344 |
| P5.G5.4 SK4 rule (T4h) | helper tests cannot fail on stubs (planted data; P5-T4h report l. 13, a recorded deviation) | - | the gate test failed on real runs (254, 259, 289, 299) |

Plausible wrong implementations checked against the tests:
- Built-in lifetime deleting one step late in both runs: fails `expected_retirement_problems` (independent r + K_T - 1
  rule) and `test_retirement_step_short_runs_K_T` (item 2). The rule function itself has no planted test, but the
  short-run test is an independent second check.
- Reader thread never joined but registry cleared: fails T2 (live thread found by name) and T1 (thread alive after gc
  must make the check raise).
- Warnings compared after filtering both to empty: unequal lists are reported (planted cases incl. one side empty); both
  sides empty through a dead capture is not caught (A13).
- PW5 tables built from a wrong expression: passes G4.4b (A12); caught by G4.2b / D-196 identity.
- PW10 with a different outcome outside the (iv) input table: not tested beyond the contract's table; by contract.
- GPU-only BL5 loop stop on an emptied set: not tested on the GPU (A6).

Item 5 result: every P5 / P5a / P5b test added in the phase failed on the code of its day by its stated mode (or by
design for G2.3c parity, D-207, and the SK4 helpers, T4h deviation), and the comparators carry planted-mutant tests that
pass at eebdf70c. Weak spots: A12 (G4.4b self-comparison), A13 (no warning-capture liveness), A6 (GPU BL-C / BL-F).

### 6. Manifests and edit history
(session 2)

### 7. Gate evidence
(session 2)

### 8. Report gates
(session 2)

### 9. Float64, GPU-only, long-horizon
(session 2)

### 10. Process deviations
(session 2)

Notes for session 2 (seen in session 1, not judged): (a) report gate G4.2c (reversed-order runs) was never run before
the gates and was added to P5-V2 (STATUS 2026-12-12 16:25), item 7 / 8; (b) a NumPy DeprecationWarning ("'generic'
unit for NumPy timedelta ... will raise an error in the future") is raised in the GPU runs (stream 0000000330), item 9;
(c) P5-P4 (PW8 factor) and P5-V2 (VERIFY ids) were not yet present, items 1 / 7 / 8.
