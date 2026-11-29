# P3-AUDIT: Phase 3 (+ P3a) gate audit

Auditor: gate-auditor, session P3-AUD1 (items 1-5); session P3-AUD2 (items 6-10).
Phase 3 head: 9c827c9c. Code and test head: 08e5e565 (`git diff --stat 08e5e565..9c827c9c` touches orchestra/DECISIONS.md,
STATUS.md, briefs/P3-A-gate-auditor.md, reports/P3-V-test-engineer.md only: checked).
Brief: orchestra/briefs/P3-A-gate-auditor.md. Phase diff: `git diff gate-P2b..08e5e565`.
Paths below are relative to /home/danliba/parcels-gpu; line numbers at 08e5e565.

Status: session 1 complete (items 1-5). Items 6-10 and the verdict: session 2.
Side check (item 6 is session 2's): `orchestra/bin/run python -I orchestra/bin/verify_manifests.py check` printed "manifests
OK" during session 1. `git status` then showed two untracked files: this report and orchestra/reports/P3-G3.2c-reported.md
(the conductor's).

## Checklist

1. Slots, releases, step grid and run path against the contract: done
2. Output (Parquet writer, metadata, stock keys, no wall-clock): done
3. Checkpoint and restart (CK1-CK13): done
4. Frozen-test changes since cbda5286: done
5. Tests can fail and exercise their claims: done
6. Manifests and edit history: session 2
7. Gate evidence: session 2
8. Fixture provenance and independence: session 2
9. Memory, risk and long-horizon notes: session 2
10. Process deviations: session 2

## Item 1. Slots, releases, step grid and run path

Code read: src/parcels/kelp/run/_run.py:519-1162, src/parcels/kelp/io/_io.py:97-180, src/parcels/_core/particleset.py
(diff), src/parcels/_core/kernel.py:217-292, src/parcels/gpu/step/_cpu.py:419-475.

| Row | Implementation (evidence) | Finding |
|---|---|---|
| SL1 transitions | FREE->PENDING only in `release_into_soa` (_run.py:243-272) called from `_release_write` (_run.py:952-977); PENDING->ACTIVE only in `activate_pending` (_run.py:288-297); ACTIVE->RETIRED only for slots of visible (ACTIVE) particles that a user kernel deleted (_run.py:1107-1108); RETIRED->FREE only in `free_retired` (_io.py:136-150) | conforms |
| SL2 queue, L, order | queue sorted by `np.lexsort((ids, step))` (_run.py:616-619); L = floor(86400/abs(dt)) (_run.py:724); write uses `searchsorted(step, step_i + L, "right")` (_run.py:960); `_one_step` writes before `activate_pending` (_run.py:985-986) | conforms |
| SL3 lowest FREE | `free[:n]` of `flatnonzero(slot_state == FREE)` (_run.py:263-264); RETIRED never taken | conforms |
| SL4 lazy sweep | sweep only when `n_free < k`, then every RETIRED slot freed to allocate_soa's FREE values (_run.py:965-973, _io.py:138-149) | conforms |
| SL5 capacity | env read once in `_setup` (_run.py:742, `resolve_capacity` _io.py:98-110: decimal >= 1 else ValueError naming the variable); refusal before any slot change, naming step, due, FREE, RETIRED, ACTIVE, PENDING, capacity and PARCELS_KELP_CAPACITY (_run.py:967-972); arrays fixed (no reallocation anywhere in _run.py) | conforms; never a silent drop |
| SL6 add | `kelp_enqueue_added` (_run.py:882-915): offset = next_id (high-water mark), T5 on the run grid and "not before the run clock" checks before any change, queue re-sorted, next_id advanced; empty set handled (particleset.py:233-238) | conforms. Minor A1-1 below |
| SL7-SL9 | no built-in lifetime; `pset._data` stock (remove_indices, concatenate); SoA in place | conforms |
| SL11 order | `_one_step`: release write, activate, bracket, step, derive (_run.py:980-1017); `add` only queues | conforms |
| SL12 | Repeat re-runs that user kernel for the Repeat particles (_run.py:1079-1083); 40 -> ValueError naming ids and SL12 (_run.py:1110-1115); 41 -> `execute_kelp` returns after the step with run.t and Parcels t advanced (_run.py:1123-1125), `ParticleSet.execute` breaks (particleset.py:483-484) | conforms. Observation A1-3 |
| R30 | `check_step_grid` (_io.py:113-132): whole-second spacing and `% a == 0.0`, offset `% a`, messages name dt, k, Δ_k / t_run_start and R30; called in `_setup` before the T5 check and before `pset._kelp` is set (_run.py:739), and in `_resumed_run` (_run.py:774); `kelp_prepare` runs before the initial write (particleset.py:440-446) | conforms |
| R31 | `_cpu.py:459-473`: non-finite ALIVE slots marked (3, 1), elem -1, removed from `idx` before any search; `_check_inputs` (dt, time_dir, dtypes) still runs first (_cpu.py:451) | conforms |
| K3-K8 | K3 (5) whole-second dt (_run.py:719-721), (5a) R30, (6) `_check_window` (_run.py:829-843), (7) `_exact_steps` (_run.py:604-613), (8) SoA via SL5 + SL2 at step 0; K5 RETIRED held at NOT_RELEASED during the call and restored (_run.py:1008-1015); K8 `_pos64` used for the queue (_run.py:746-747) | conforms. The 1e-6 s window tolerance (_run.py:840) and the 1e-6 bracket tolerances (_run.py:351, 370, 409) predate Phase 3 (present at gate-P2b) and are KELP's: not a loosening |

Stock path unchanged (particleset.py / particlefile.py diff): every new branch is guarded by `vars(self).get("_kelp")` (add,
particleset.py:228-231), `self._kernel._kelp_path` (execute, particleset.py:442-446, 483-484) or `vars(pset).get("_kelp")`
(writer, particlefile.py:169); with the guard false the code is the stock code (the writer's `pa.table(columns)` builds the
same table as the old inline dict; `get_schema(kelp_extras=False)` is the old schema). The fork's own stock-path regression
and the O11 (c) / O2 stock-path tests (output suite, 80/80 at 08e5e565) exercise this. No side effect found on a set that
never ran on the KELP path. Observation A1-2: the guard is per set, not per call.

Design choice of P3-B2a ("execute takes start_time from the run clock, stock uses min(t)"; kelp_prepare, _run.py:865-868):
- Consistent with the contract. v1.16 T1 (the run loop owns one global clock), T4 (step_i continues across calls and
  restarts), SL6 (2) (added releases at or after the run clock) and CK13's in-process control U' all presuppose that a
  later call starts at the run clock. Stock min(t) would let a call start at a queued release time, i.e. skip steps of the
  global grid, and `step0 = round((run.t - t_run_start)/dt)` (_run.py:1040) would then disagree with the call's start.
- Observable to a user only when no particle of the set is ACTIVE at the call (every ACTIVE particle's Parcels t equals
  run.t: `advance_parcels_t` _run.py:1042-1050; queued / PENDING particles have t >= run.t by SL6 (2) and SL9). Example: all
  live particles deleted, the rest queued for a later day: stock would start the call (and its initial write, and
  `runtime`) at that later release time; the fork starts at run.t and steps through the gap. The contract nowhere states
  this rule in words for later calls (O6 says "the call's start time"). Minor documentation gap (A1-4), no defect.

Issues of item 1:
- A1-1 (minor): `ParticleSet.add` calls `kelp_enqueue_added` (mutates run.queue and next_id) before the stock concatenation
  (particleset.py:228-249). A non-ValueError failure of the concatenation (e.g. an added set of another pclass:
  `np.concatenate` on missing keys raises KeyError) leaves queued ids that are not in Parcels' data; at their release write
  they would get a slot and never be visible or written. Refusals by ValueError are clean, as the comment claims. Not
  reachable through `assert type(particles) is type(self)` with the same pclass; reachable with two sets of the same type and
  different pclass.
- A1-2 (minor, observation): a set that ran on the KELP path and is later executed with a stock kernel list goes through
  the stock kernel loop but keeps `_kelp`; its output file then gets the two KELP columns and the KELP metadata from a stale
  SoA (particlefile.py:169), and `add` keeps using the KELP queue. The contract (K2) chooses the path per call and does not
  say what mixing does. Not a gate matter; worth a refusal in Phase 4/5.
- A1-3 (minor, observation): on StopAllExecution 41 `ParticleSet.execute` breaks before the output block (particleset.py:
  483-484), so a step that ends on an output time writes no row for that time in this call; the next call's initial write
  at run.t supplies it. SL12 only fixes positions and clock; consistent, but undocumented. On StopExecution 40 the ValueError
  is raised after the SoA step and run.t advance (_run.py:1056, 1110-1115) while Parcels t is not advanced: the set is not
  resumable in-process after that error (the contract only asks for the ValueError).
- A1-4 (minor, contract wording): "a later execute call starts at the run clock" is implied by T1 / T4 but not written in
  K3 / O6; recommend one sentence in v1.39 O6 or v1.24 K3 at the next contract step.

## Item 2. Output

Code: src/parcels/_core/particlefile.py:32-58, 166-207; src/parcels/kelp/io/_io.py:37-53, 183-251.

| Row | Evidence | Finding |
|---|---|---|
| O1 | same `ParticleFile`, one `write_table` per write (particlefile.py:207) | conforms |
| O2 | `get_schema(..., kelp_extras=True)` appends `kelp_status`, `failure_reason` as pa.int8 after the pclass fields (particlefile.py:53-57) | conforms |
| O3 | `kelp_output_codes` (_io.py:184-204): PENDING / ACTIVE slot pair; queued -> (4, 0); RETIRED / FREE / unknown ids -> ValueError (not silently written). Initial write of a first call: `kelp_prepare` runs before it (particleset.py:440-446) and no release write has run, so every id is queued -> (4, 0) (D-090) | conforms |
| O4 / O5 | rows chosen by stock `_to_write_particles` on Parcels' t; deleted particles leave Parcels' data in their deletion step (_run.py:1119-1121) | conforms |
| O6 / O12 | outputdt multiple, window, R30, O12 names checked in `kelp_prepare` before the initial write and before `pset._kelp` is set (_run.py:852-874) | conforms |
| O7 (1)/(2) | `{**self.metadata, **kelp_output_metadata(pset)}`: stock keys first in stock order, then `OUTPUT_METADATA_KEYS` in order, asserted (_io.py:207-224); only for a set with `_kelp` | conforms |
| O8 | `parcels_fork_commit` (_io.py:227-251): realpath of the imported `parcels`, its src/ parent, `git -C <top>`, GIT_* removed from the environment, `status --porcelain --untracked-files=no -- src`, cached per process; "unknown" on any failure | conforms; it names the checkout the package was imported from, so a wrong-checkout import is visible in every output file and checkpoint |
| O9 | `OUTPUT_STATUS_ATTRS` / `OUTPUT_REASON_ATTRS` equal the contract strings (_io.py:40-49) | conforms |
| SC1-SC7 | counting is test-side (tests/contract/output/_out.py, test_g32b_*); the code side is O3 / O4 and R31 | see item 5 |

- Stock-path file: stock keys only. With `_kelp` absent, `metadata = self.metadata` and `kelp_extras=False`
  (particlefile.py:172-180). Tested by test_g32a_schema.py:175 (five stock columns) and :364 (O11 (c): fork stock path equal to
  the stock reference except parcels_version).
- No wall-clock value in the schema. The O7 (2) values are config, mesh source, dt, t_run_start and the commit; there is no
  time, host or pid. The stock keys hold no time either. The only wall-clock value in Phase 3 is `created_utc` in the
  checkpoint's meta (_io.py:326), which CK9 requires and which CK13 does not compare. Tested by
  test_g32a_schema.py:244 (two runs, identical schemas).
- Caveat (minor, A2-1): `parcels_fork_commit` gets "-dirty" from a modified tracked file under src/. So a run from a dirty
  tree and a run from a clean tree at the same HEAD write different schemas. That is intended (O8), but SL10 / CK13 "identical
  schemas" holds only between runs from the same tree state. It holds in every test, since all processes of one test share a
  tree.

No issue of severity above minor in item 2.

## Item 3. Checkpoint and restart (CK1-CK13)

Code: src/parcels/kelp/io/_io.py:254-484; src/parcels/kelp/run/_run.py:759-797, 846-879.

| Row | Evidence | Finding |
|---|---|---|
| CK1 | ValueError naming CK1 if `_kelp` absent (_io.py:277-280); only callable between execute calls (a plain function) | conforms |
| CK2-CK6 | every SoA field, queue, clock_f8 / clock_i8, file_times, every `pset._data` array, `_pos64`, pclass variable list (_io.py:310-337); object dtype refused naming the variable (_io.py:288-291) | conforms |
| CK7 | config strings, mesh_source, mesh_sha256 and size, U / V sources (provenance) (_io.py:329-334) | conforms |
| CK9 | format, version 1, created_utc ISO Z, parcels_version, parcels_fork_commit; reader refuses another format / version naming CK9 (_io.py:391-397) | conforms |
| CK10 atomic | `mkstemp` in the target directory, `np.savez` into the fd, `flush`, `fsync`, `os.replace`; temp unlinked on any BaseException (_io.py:340-353); `.npz` suffix and existing path (unless overwrite) refused naming CK10 (_io.py:281-286); read with `allow_pickle=False` (_io.py:378) | conforms. The directory is not fsync'ed after the replace (durability after a power loss, not atomicity; the contract asks for neither): note only |
| CK11 (1)-(5) | read checks (members, dtypes, lengths, naming the member: _io.py:357-431); pclass names, dtype, to_write and order (_io.py:442-459); mesh exists, size, sha256 (error text names mesh_size / mesh_sha256: _io.py:463-471); `_check_mesh` node and U / V dims check (_run.py:767); fieldset file_times bit-equal naming CK11 (4) (_run.py:770-772); R30 re-check (_run.py:774); clock consistency t == t_run_start + step_next·dt (_run.py:775-777); new arrays with copied bytes, same capacity (_run.py:785); queue, next_id, L from the file (_run.py:783-790); next execute does not re-run K3 (`fresh` false, _run.py:857-860) and needs the saved dt (_run.py:862-864) | conforms |
| no env read on resume | `resume_from_checkpoint` calls `resolve_run_config` (never reads env or files: _run.py:129-166) with the saved keys; `resolve_capacity` is not called; capacity = the saved SoA length; `kelp_prepare` sees `_kelp` already set and skips `_setup` (the only env reader: _run.py:653, 742) | conforms; mutation-tested (5.4 M2) |
| CK8 cache rebuilt | `_KelpRun()` starts with an empty `cache` and `build_counts`; records are built lazily by `_record` (_run.py:919-926) | conforms; tested (test_g33_continuation.py:173-179, 229-233) |
| CK11 log | C6 line plus `KELP path: resumed from checkpoint <path> at step <n>` emitted at the first execute (_run.py:794-796, 875-878) | conforms |

ck13_driver design (tests/contract/runloop/scripts/ck13_driver.py, test_g33_continuation.py, _rl.py:236-243, 431-492):
- Process boundary: yes. Every segment (U, the control U', each C segment) is a separate `subprocess.run` of
  `orchestra/bin/run python ck13_driver.py` (_rl.py:487-492), with every PARCELS_KELP_* variable removed from the child
  environment. The resumed segment gets only the checkpoint path (`--ckpt-in`) and rebuilds the fieldset itself. Nothing is
  shared in memory: the record cache and the Numba / mesh caches are rebuilt.
- Bits: yes. State dumps (`state_dump`, _rl.py:432-455: every SoA column, every `pset._data` array, `_pos64`, queue, both
  clock arrays, the pdata key order) are compared with `same_array`, i.e. dtype string + shape + `tobytes()` (_rl.py:236-243).
  That is a bit comparison (NaN payloads, signed zeros). Output row groups are compared column by column with the same
  function and the column order (_rl.py:421-428).
- Cases: (i) tc = 360; (ii) tc = 361 with the O13 control; (iii) the SL8 scenario with a chain of two restarts (the second
  checkpoint written by a resumed process), the add at day 3 inside the resumed segment, RETIRED slots, a non-empty queue,
  the R31 NaN particle and an OUTSIDE particle, each asserted present (test_g33_continuation.py:201-226). CK8 build counts
  are asserted for the resumed segments (:173-179, :229-233).
- Limits (minor, A3-1): the resumed segment of case (iii) runs under the same PARCELS_KELP_CAPACITY (400) and the same config
  file as the first segment (ck13_driver.py:71-73), so case (iii) alone cannot see an env read on resume. That is covered
  separately by test_g33_resume.py:61-71 (capacity 5 in the env against 30 in the file; another config file).
  `test_ck12_scope_every_process_ran_on_this_host_and_build` (:236-242) asserts only `calls >= 1`: its name claims a host /
  build check it does not make. It is vacuous but harmless, since all processes are local children.
- A3-2 (minor, contract scope): resume verifies the mesh by sha256 but not the forcing data (U / V values) or the W file of
  `w_source = file` beyond its time axis (_run.py:778-779, 800-825). CK8 (1) assumes `build_record_velocity` depends on
  "fieldset data", so a resumed run on edited forcing files with the same times continues silently with other values. This is
  as the contract is written (CK7 hashes the mesh only; the fieldset sources are "provenance only"). Recommend that Phase 5
  (long horizons, many restarts) consider hashing the forcing and W files.
- A3-3 (minor): resume does not cross-check derived bookkeeping against the arrays: L against floor(86400/abs(dt)), next_id
  against the largest id in SoA / queue / pdata, the id->slot map against duplicate ids. A hand-edited or corrupted
  checkpoint with a consistent format would resume. Not required by CK11.

Item 3 has no issue of severity above minor. The atomic write, refusals, no env read, capacity from file, R30 re-check,
rebuilt cache and a process-crossing bitwise CK13 are all present.

## Item 4. Frozen-test changes since cbda5286 (worked out independently from git)

Commands: `git log --format='%h %s' cbda5286..HEAD -- tests/` and `git diff cbda5286 HEAD -- tests/`.
- Two commits touch tests/: a5fa9f78 (P3-T4d, D-093) and 874363b8 (P3-T4e, D-094).
- Three files changed: tests/contract/runloop/test_g31_step_grid.py (+8 / -2), tests/contract/runloop/test_g33_restart_keys.py
  (1 line), tests/MANIFEST.sha256 (exactly those two hashes).
- Nothing else under tests/ changed: check.py, conftest.py, expected_ids/*.json, the golden manifest and every other test file
  are byte-identical to the freeze. `git status --ignored tests/` shows only `__pycache__`.
- No change to orchestra/contracts/ or orchestra/bin/ since cbda5286 (`git diff --stat cbda5286 HEAD -- orchestra/contracts
  orchestra/bin` is empty). So no tolerance, gate or expected-id list moved with the test changes.

### Change 4.1: test_g31_step_grid.py::test_record_times_with_spacing_86401_refused_for_dt_above_1 (D-093, P3-T4d, a5fa9f78)

- Before: for dt in {2, 7, 1200, -1200}, record times (0, 86400, 172801), t_run_start 0: refused, and the message contains
  "R30" and "86401".
- After: the same refusal and "R30". `offending` = every spacing Δ_k with Δ_k % abs(dt) != 0, computed in the test; the
  message must contain str(Δ_k) for every offending Δ_k (tests/contract/runloop/test_g31_step_grid.py:52-61). A premise
  assert checks that the list is non-empty.
- Reason: D-093 (orchestra/DECISIONS.md:1323-1332). For dt = 7, 86401 = 7·12343, so Δ_1 is not offending. Only
  Δ_0 = 86400 offends (86400 % 7 = 6; checked). R30 asks the message to name "the offending k and Δ_k", so no conforming
  implementation could pass [7.0]. P3-B2a hit it (report: "the message correctly names Δ_0").
- Effect per parameter, against the contract row R30:
  - dt = 2, 1200, -1200: `offending` == [86401] (86400 is a multiple of each), so the assertion is the old one. EQUIVALENT.
  - dt = 7: STRICTER, and attainable. The old check demanded a non-offending spacing. It was passed only by a non-conforming
    message that names 86401, e.g. an implementation that tests only the last spacing, or uses `Δ % dt` on the wrong
    operand, or always prints Δ_{n-2}. Such an implementation now fails [7.0]. The new check is failed by one that
    misses Δ_0.
- What a wrong implementation would now pass that it failed before: I found none. An implementation that names every
  spacing (offending or not) passes both versions. Neither version checks that k or dt are named, although R30 asks for
  them. That gap is unchanged by D-093 (the other R30 tests assert "R30" and the value).
- Residual weakness (unchanged, minor): `str(delta) in msg` is a substring test ("86400" would also match "864000"). For
  these values no false pass is plausible.
- Verdict: no loosening. Conductor-approved test change during BUILD (ORCHESTRA.md:146, D-093 logged in 7409206b before the
  fix commit a5fa9f78); the contract is unchanged; it awaits the human's ratification (DECISIONS.md:1332).

### Change 4.2: test_g33_restart_keys.py::test_two_releases_of_three_then_restart_then_add_three_gives_ids_6_7_8 (D-094, P3-T4e, 874363b8)

- Before: the first segment ran under `_rl.run_env(tmp_path)`, i.e. no PARCELS_KELP_CAPACITY. By SL5, capacity = N0 = 6,
  and all 6 particles were ACTIVE from step 0.
- After: `_rl.run_env(tmp_path, 10)` (test_g33_restart_keys.py:37): capacity 10 for the life of the set. Nothing else
  changed: the asserted ids [0..5], next_id 6 after resume, ids 6, 7, 8 after `add`, next_id 9, queue [6, 7, 8], and after one
  more step all 9 ids in slots.
- Reason: D-094 (DECISIONS.md:1334-1343). The test adds 3 particles due at step 3 after the resume, and capacity is
  restored from the file (CK2 / CK11; PARCELS_KELP_CAPACITY not read on resume). With capacity 6 and 6 ACTIVE slots, SL5
  requires a ValueError at that release write, while the test's final step expected success. So no conforming
  implementation could pass it. I re-derived this from SL5, CK11 and the test text: correct.
- Effect, against the rows the test cites (CK4, CK5, v1.14 I2, v1.15 G2, v1.16 T4, CK13 case (iv)):
  - The id / clock assertions are identical: EQUIVALENT.
  - Against SL5 / CK11: the old version was satisfiable only by a wrong implementation. Examples: a SoA that grows, or a
    resume / next execute that takes capacity from N0 of the resumed set plus its additions (>= 9) instead of the file.
  - The new version requires the saved capacity (10) to hold 9 particles at step 3. An implementation that restores
    capacity as N0 = 6 (ignoring the file) or re-reads the now-unset PARCELS_KELP_CAPACITY now fails, at the release write
    of step 3. Before, it failed only by accident together with every conforming implementation. STRICTER. Confirmed by
    mutation M2 (5.4): a resume that recomputes capacity fails this test.
- What a wrong implementation would now pass that it failed before: a "growable SoA" or "capacity recomputed >= 9 on
  resume" implementation passes both versions. So nothing passes now that failed before, except a conforming one.
- The capacity refusal itself (SL5) is not this test's subject. It stays gated by the runloop SL5 tests (test_g31_releases.py,
  the "lifetime 3 days raises at step 144" case). Its env-independence on resume is gated by test_g33_resume.py:61-71 (env 5
  vs file 30).
- Verdict: no loosening. Process as for 4.1 (D-094 logged in the same commit as the fix, 874363b8; contract unchanged; for
  the human's ratification, DECISIONS.md:1343).

### Item 4 conclusion

No change loosened a check. Both changes made an unattainable assertion attainable for a conforming implementation without
removing any assertion. The step_grid change is stricter for dt = 7. The restart_keys change is stricter on CK11's
capacity-from-file and equivalent on the ids. Neither needed a contract change. Both are conductor approvals under
ORCHESTRA.md:146 that await the human's ratification. This is a process point for item 10, not a defect.

### Comparison with orchestra/reports/P3-frozen-test-changes.md (read after the above was written)

- Same two changes and same file set. Same reasons. Same "not looser" conclusion. No change is missing from the
  conductor's list.
- Two wording differences, neither changing the verdict:
  - D-093: the conductor labels dt = 7 "corrected". I classify it STRICTER: it now catches an implementation that names a
    non-offending spacing.
  - D-094: the conductor labels it "equivalent" and notes the implicit saved-capacity check. I classify it equivalent on
    its cited rows and STRICTER on CK11 capacity.
- One factual slip in the conductor's text: "a capacity recomputed as N0 = 6 ... raises at the add". It raises at the
  release write of step 3, inside the next execute. `add` only queues (SL11; _run.py:882-915). Harmless.

## Item 5. Tests can fail and exercise their claims

### 5.1 Stub-failure records (E5) against the frozen ids

Script: a read-only comparison of the stub-failure records with tests/contract/expected_ids/*.json at 08e5e565.

| suite | stub record (~/.orchestra-results/) | frozen ids (new in P3) | missing from record | passed on the record | failure classes of the rest |
|---|---|---|---|---|---|
| runloop | runloop/20261128T190744040349Z-37bd046b15-main.json | 102 | 0 | 0 | stub 79, assert 20, code 3 |
| output | output/20261128T192639229031Z-499677fcc9-main.json | 80 | 0 | 10 | assert 67, stub 3 |
| kelpstep (P3a files test_g2*a_*) | kelpstep/20261128T204156143604Z-d785d12350-dirty-main.json | 35 | 0 | 30 | stub 4, assert 1 |
| conversion (test_g11b_*) | conversion/20261128T191548788078Z-eaaaa17e70-dirty-main.json | 22 | 0 | 4 | assert 10, code 8 |
| harness (G0.1a, G0.6a) | harness/20261122T204155590908Z-353ca9abc1-HEAD.json and 20261122T204259744226Z-353ca9abc1-HEAD.json (the old check.py at 353ca9ab) | 9 | 0 | 0 | all 9 failed |

- Every new id is in a record. Every id that did not pass failed (none was skipped). No "other" class.
- 44 new ids passed when the suite was frozen. E5 allows this if they are listed, and the P3-T4b report lists and explains
  them (orchestra/reports/P3-T4b-test-engineer.md:23-30):
  - output 10: 3 F-O script-text tests, 5 F-A fixture-only checks and 2 mechanism self-tests;
  - kelpstep 30: these P3a tests pin Phase 2 behaviour that already existed (step pins, kernel plug-in, PK3), plus the
    AU1 scan, the M2 probe and the thread-count test after D-091;
  - conversion 4: AU7 W-marker refusals that already existed.
- Gap (minor, A5-1): for the 30 kelpstep and 4 conversion P3a tests that never failed, the only recorded can-fail evidence
  is their built-in self-tests (scan self-test, comparison self-test). P3-T4c reports a stub-tree run at 88be519f^ for the
  D-091 tests ("4 of 6 fail") with no results file. The worktree was removed. I therefore ran the mutations in 5.4, which
  show that the AU1 scan, the step pins, the K2 refusal and PK3 can fail. The 4 conversion AU7 tests were not mutated.
- Gap (minor, A5-2): the runloop and output stub records predate the freeze. Their test files were untracked at the
  record commits (37bd046b, 499677fc): `git diff --stat <record commit> cbda5286 -- tests/contract/<suite>` shows every
  file as added. So the record cannot be tied by git to the frozen bytes. It can only be tied by the untracked-content part
  of `tree_fp`. The runloop record's own `tree_fp != tree_fp_end`, so the tree changed during that run.
  - P3-T4c says only the conftest classification changed afterwards. Nothing contradicts that, but it cannot be checked
    from git.
  - The two later test changes (D-093, D-094) each have their own stub run (runloop/20261128T223551329495Z-7409206bd4-dirty
    and 20261128T233608389642Z-a5fa9f78e4-dirty; P3-T4d / P3-T4e reports).
  - The record reports `dirty False` because check.py's dirty flag ignores untracked files (tests/check.py:85). That is
    acceptable only because gate evidence also compares `tree_fp` (check.py:277). Cross-reference for item 7.

### 5.2 Do the tests check what tolerances.yaml P3 / P3a say?

- The P3 and P3a entries list their test files (tolerances.yaml P3: G3.1 slot_stability ... G3.3 restart_keys; P3a: G0.1a ...
  G2.3a kernel_plugin), and every listed file exists in the frozen set.
- Exact entries (abs 0, rel 0) are tested by bit comparison. Examples: `_rl.same_array` = dtype + shape + bytes
  (tests/contract/runloop/_rl.py:236-243); `compare_children` uses `view(np.uint64)` (test_g21a_math_mode.py:424-438). None
  uses `==` on floats or `isclose`.
- Numeric thresholds are hard-coded equal to the yaml values, not loosened:
  - analytic_interior: h <= 1e-5 m, v <= 1e-6 m (test_g32b_analytic.py:214, 223), with the point count asserted (60 x 61)
    and an all-finite assert first (:197-200);
  - edge_counts_execute: 1e-6 m (test_g32b_edge_counts.py:115).
- No rtol / atol / isclose / allclose in the P3 test files that gate, beyond these.
- thread_count: matches the v1.45 entry. In the P3-V record the children ran 1 and 6 threads (omp), 10,000 particles, and
  compared bitwise (kelpstep/20261129T002953727974Z-08e5e56528-main.json, extra of
  test_step_result_is_bitwise_independent_of_the_numba_thread_count). The host has 6 CPUs.
- AU1 scan: 21 modules scanned; 5 of 5 allow-listed functions carry parallel=True (same record). The scan self-test plants
  fastmath, an accumulator, parallel=True off the list and an fma. Mutation M5 below plants parallel=True on a real unlisted
  function and is caught.
- Limit of the thread-count test (note, not an issue): one step from one state (start_h000), as v1.45 TC2 specifies. A
  thread-dependent result that only shows on other states or after many steps would pass. Long-horizon thread
  independence is shown only indirectly: G2.1 trajectory and G3.3 continuation run under the default thread count, and
  agree with KELP and with themselves.

### 5.3 Plausible wrong implementations: does a test catch them? (reading)

| wrong implementation | catching test(s) | how |
|---|---|---|
| resume recomputes capacity (env or N0) | test_g33_resume.py:61-71; test_g33_restart_keys.py:32 (after D-094) | env 5 vs file 30 asserted; 9 particles must fit the saved 10 |
| resume reads PARCELS_KELP_CONFIG | test_g33_resume.py:61-71 | another config file in the env; `kelp_run_config` must equal the saved one |
| writer drops rows (RETIRED / OUTSIDE / queued) | test_g32a_rows.py O4 tests (:154-190); test_g32b_* SC1 "missing row fails" (_out.py `sc1_problems`) | per-id row pattern; a missing row of a released, undeleted id is a failure |
| writer writes RETIRED rows after deletion | test_g32a_rows.py:185 | no row after the deletion step |
| non-atomic checkpoint | test_g33_checkpoint_file.py:234-252 | `os.replace` monkeypatched to raise: no file under the final name, an existing checkpoint unchanged |
| eager free sweep | test_g31_slot_states.py:124-175 | RETIRED values kept until a write needs the slot |
| record cache not rebuilt, or rebuilt twice | test_g33_continuation.py:173-179, 229-233 | build counts per record == 1 since the resume |
| a CK13 that never crosses a process | design: every segment is a separate subprocess (item 3) | — |

Weak spots found by reading:
- A3-1 (above): the CK12 test is vacuous.
- A5-3 (minor): `test_ck10_failing_replace...` catches a writer that skips `os.replace`. It does not catch one that writes
  the temporary file, renames with `os.rename`, and lacks `fsync`. The fsync is not tested; it cannot be tested portably.
  Accepted.

### 5.4 Mutation runs (scratch copies outside the repository)

Method:
- `git archive 08e5e565 src tests orchestra/bin pyproject.toml` into the session scratchpad
  (/tmp/claude-1000/-home-danliba-parcels-gpu/6e1daeff-4d2c-4f41-8358-089a6cc877d7/scratchpad/base), plus `git init` so
  orchestra/bin/run resolves.
- One planted defect per copy (scratchpad/mutate.py, mutate2.py). Each pattern is asserted to match exactly once.
- pytest runs through the copy's orchestra/bin/run with ORCHESTRA_PIXI_ENV = the main checkout's default env, and
  `-p no:cacheprovider`.
- Nothing is written to ~/.orchestra-results (no ORCHESTRA_RESULTS_FILE) and nothing in the repository.
- Logs: scratchpad/mutrun.log, mutrun2.log.

Baselines on the unmodified copy all pass:
- resume + restart_keys 2/2;
- atomic 1/1;
- AU1 scan 1/1;
- test_g31_releases + test_g31_slot_states 22/22;
- test_g32a_rows 15/15;
- step_pins time_dir 8/8;
- kernel_plugin K2 + PK3 5/5.

| id | planted defect | file | tests run | result |
|---|---|---|---|---|
| M1 | R30 checks only the last record spacing | kelp/io/_io.py `check_step_grid` | test_g31_step_grid.py | CAUGHT: [7.0] fails (no refusal: Δ_1 is a multiple of 7) |
| M2 | resume recomputes capacity (`resolve_capacity` of the slots in use; env if set) | kelp/run/_run.py `_resumed_run` | test_g33_resume.py::test_saved_config..., test_g33_restart_keys.py::test_two_releases... | CAUGHT by both (the second is the D-094 test) |
| M3 | checkpoint written straight to the final name (`np.savez(target)`) | kelp/io/_io.py `write_checkpoint` | test_g33_checkpoint_file.py::test_ck10_failing_replace... | CAUGHT |
| M4 | writer drops the rows of OUTSIDE particles | _core/particlefile.py `write` | test_g32a_rows.py | CAUGHT: 4 of 15 fail (O3 state machine, O4 row rule, O4 designed codes, O3 last-write pair) |
| M5 | `parallel=True` on an unlisted `@njit` (the first in gpu/step/_cgrid.py) | gpu/step/_cgrid.py | test_g21a_math_mode.py::test_parallel_true_only_on_the_allow_list... | CAUGHT |
| M6 | eager free sweep at the deletion step | kelp/run/_run.py `execute_kelp` | test_g31_releases.py, test_g31_slot_states.py -k sl4 | CAUGHT: test_sl7_deleted_in_the_step..., test_sl3_sl4_sweep..., test_sl4_no_sweep_while_a_free_slot_remains |
| M7 | the step accepts any time_dir | gpu/step/_cpu.py `_check_inputs` | test_g22a_step_pins.py -k time_dir | CAUGHT: [0.0], [2.0], [-0.5] fail. [nan] still passes, because a ValueError is raised later in the step before any slot changes. Acceptable |
| M8 | KELP kernel allowed twice | _core/kernel.py `_is_kelp_path` | test_g23a_kernel_plugin.py -k refused_kernel_lists | CAUGHT: [kelp_twice] |
| M9 | `import kelp` in a never-called function | kelp/io/_io.py | test_g23a_kernel_plugin.py -k pk3 | CAUGHT |

Every planted defect was caught by the test that claims the row. That includes the three wrong implementations the brief
names: a resume that recomputes capacity, a writer that drops rows, and a checkpoint that is not atomic.

### Item 5 conclusion

- Every new P3 / P3a id failed on a stub record, or is listed as passing with a reason.
- The tests check the tolerances.yaml quantities with the stated thresholds and bit rules. No tolerance is loosened through
  code: the only hard-coded thresholds equal the yaml values, and the 1e-6 s time tolerances in _run.py predate Phase 3
  and are KELP's.
- Nine planted defects were all caught.
- No float64 leak and no GPU math-mode question arise in Phase 3: there is no GPU code, and the CPU math mode is gated by
  the AU1 scan and the thread-count test.
- The fork is imported from the checkout: orchestra/bin/run puts `<toplevel>/src` first on PYTHONPATH (orchestra/bin/run:23),
  and `parcels_fork_commit` records the imported checkout's HEAD in every output and checkpoint.
- Issues: minor only (A5-1, A5-2, A5-3).

## Notes for session 2 (cross-references, not findings of items 6-10)

- Item 7: check.py's `dirty` ignores untracked files (tests/check.py:85). Gate evidence relies on `tree_fp` (check.py:277) for
  untracked content. The stub records show that runs on untracked test files report `dirty False`.
- Item 9, behaviour that only long horizons or season-scale runs would expose (no defect at Phase 3 scale):
  - `execute_kelp` maps every Parcels particle to its slot on every step (`run.lookup`, a searchsorted over all ids,
    _run.py:1058-1063). With queued particles included (SL9), that is O(N log N) per step for N up to 4.46 M.
  - `kelp_output_codes` runs `np.isin` against the whole queue at every write (_io.py:197).
  - `_release_write` copies the whole remaining queue at each write (_run.py:976).
  - These are Phase 4 / 5 performance items, alongside D-083.
- Item 10: D-093 and D-094 are conductor approvals awaiting the human's ratification (item 4).

## Issues so far (session 1)

| id | severity | item | summary | evidence |
|---|---|---|---|---|
| A1-1 | minor | 1 | `add` enqueues before the stock concatenation; a non-ValueError failure leaves orphan queue entries | particleset.py:228-249, _run.py:882-915 |
| A1-2 | minor | 1 | a KELP-path set later executed with stock kernels keeps `_kelp` (KELP columns from a stale SoA) | particlefile.py:169 |
| A1-3 | minor | 1 | 41 skips the output write of that step boundary; 40 leaves run.t and Parcels t out of step after the error | particleset.py:483-484, _run.py:1056, 1110-1115 |
| A1-4 | minor | 1 | "a later call starts at the run clock" not written in the contract (P3-B2a design choice is consistent) | _run.py:865-868 |
| A2-1 | minor | 2 | "-dirty" makes schemas differ between dirty and clean trees (intended by O8) | _io.py:246-249 |
| A3-1 | minor | 3 | case (iii) resume shares env with segment 1; CK12 test vacuous | ck13_driver.py:71-73, test_g33_continuation.py:236-242 |
| A3-2 | minor | 3 | resume does not verify forcing / W file content (contract scope; Phase 5) | _run.py:759-797 |
| A3-3 | minor | 3 | resume does not cross-check L, next_id, duplicate ids | _run.py:773-793 |
| A5-1 | minor | 5 | 34 P3a tests never failed in a record; can-fail shown by self-tests and by this audit's mutations (conversion AU7 not mutated) | 5.1, 5.4 |
| A5-2 | minor | 5 | runloop / output stub records ran on untracked test files before the freeze; not tied to frozen bytes by git | runloop/20261128T190744040349Z-37bd046b15-main.json (tree_fp != tree_fp_end) |
| A5-3 | minor | 5 | fsync of the checkpoint not tested (not portably testable) | test_g33_checkpoint_file.py:234-252 |

No blocker and no major issue in items 1-5. No frozen-test change loosened a check.

## Verdict

Session 2.
