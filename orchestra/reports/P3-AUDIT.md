# P3-AUDIT: Phase 3 (+ P3a) gate audit

Auditor: gate-auditor, session P3-AUD1 (items 1-5); session P3-AUD2 (items 6-10).
Phase 3 head: 9c827c9c. Code and test head: 08e5e565 (`git diff --stat 08e5e565..9c827c9c` touches orchestra/DECISIONS.md,
STATUS.md, briefs/P3-A-gate-auditor.md, reports/P3-V-test-engineer.md only: checked).
Brief: orchestra/briefs/P3-A-gate-auditor.md. Phase diff: `git diff gate-P2b..08e5e565`.
Paths below are relative to /home/danliba/parcels-gpu; line numbers at 08e5e565.

Status: session 1 complete (items 1-5). Session 2 complete (items 6-10 and the verdict), at HEAD 3daccbe4.
Side check (item 6 is session 2's): `orchestra/bin/run python -I orchestra/bin/verify_manifests.py check` printed "manifests
OK" during session 1. `git status` then showed two untracked files: this report and orchestra/reports/P3-G3.2c-reported.md
(the conductor's).

## Checklist

1. Slots, releases, step grid and run path against the contract: done
2. Output (Parquet writer, metadata, stock keys, no wall-clock): done
3. Checkpoint and restart (CK1-CK13): done
4. Frozen-test changes since cbda5286: done
5. Tests can fail and exercise their claims: done
6. Manifests and edit history: done (session 2)
7. Gate evidence: done (session 2)
8. Fixture provenance and independence: done (session 2)
9. Memory, risk and long-horizon notes: done (session 2)
10. Process deviations: done (session 2)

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

## Session 2 cross-references to items 1-5 (added by P3-AUD2; items 1-5 above are unchanged)

- A5-1: the 4 conversion AU7 W-marker tests are now mutation-tested (M10). Scratch base copy of session 1, runtime patch
  only (scratchpad/au7_runner.py wraps `parcels.kelp.run.interfaces.read_tsw` so that a W land marker at a frame cell,
  j == 0 or i == 0, is accepted, as if AU7's T/S element-cell restriction applied to W; no file changed). Base: 4 passed.
  Mutant: 4 of 4 fail (test_g11b_tsw_frame.py:115, "DID NOT RAISE"). A file edit of the scratch copy's src/ was refused by
  the guard (rule /src/), hence the runtime patch. With M1-M10, every P3a group that never failed on a stub has a recorded
  can-fail demonstration. A5-1 stays minor (the evidence is this audit's, not a results file).
- A5-2 / the note on `dirty`: the P3-V gate evidence has tree_fp = tree_fp_end = sha256 of empty input, i.e. no tracked
  change and no untracked file (item 7.1). The P3-V evidence does not depend on the untracked-file reasoning.

## Item 6. Manifests and edit history

`orchestra/bin/run python -I orchestra/bin/verify_manifests.py check` at HEAD 3daccbe4, clean tree: "manifests OK", rc 0.
`git diff --stat 08e5e565..HEAD` touches orchestra/DECISIONS.md, STATUS.md, briefs/P3-A-gate-auditor.md,
reports/{P3-AUDIT, P3-G3.2c-reported, P3-V-test-engineer, P3-frozen-test-changes}.md only. No contract, bin, test or src
file changed after 08e5e565. orchestra/bin (INFRA.sha256 scope) is unchanged since gate-P2b (`git log gate-P2b..HEAD --
orchestra/bin` empty).

### 6.1 Every contract change since gate-P2b

Method: scratchpad/yamldiff.py loads tolerances.yaml and gates.yaml at gate-P2b, 353ca9ab, 11d2110f, c89e51da, 61ce6ea3,
e2d49750, 499677fc, b3377a8e, d785d123, cbda5286 and 08e5e565 (`git show`), flattens every field and diffs consecutive
versions. Text fields: quantity, reason, note, status, reference, metric, nan_rule, dataset, horizon. Every other field
(abs, rel, thresholds, exact_expected, subsets, tests, kind, suite, gpu, heavy ...) is "non-text".

| commit | files | decision | approved by | non-text fields changed | pre-existing fields modified |
|---|---|---|---|---|---|
| 353ca9ab | MERGE_SPEC, gates, tolerances | D-071, D-072 | human (D-073) | 139 (tolerances) and 66 (gates), all additions (groups P3, P3a, `suites`) | none in the YAMLs; MERGE_SPEC dated pointers in v1.12 S2/S12, v1.14 I4, v1.16 T4, v1.18 PK4, v1.24 K3/K5/K7, v1.25 C6, v1.26 F3/F5, v1.30 U4, as D-071/D-072 list them; the F3 clarification ratified in D-073 |
| 61ce6ea3 | all three | D-078 (content), D-079 (text); D-076 (2), D-077 text | human (D-078); D-054 for the clarifications | 0 | tolerances P3.G3.2b analytic_interior quantity, reason; P3.G3.2c quantity, reason; gates G3.2c note; SC5 formula (human, D-078) |
| 499677fc | MERGE_SPEC | D-088 | conductor under D-054 | 0 | SL8 (3) text |
| b3377a8e | MERGE_SPEC, tolerances | D-090 | conductor under D-054 | 0 | slot_stability, analytic_interior, edge_counts_execute quantity texts; SC2 (1), SC4 (1) T = 0 clause |
| d785d123 | MERGE_SPEC, tolerances | D-091 (human), D-092 | human; interpretations by the conductor | 5, all in the new P3a.G2.1a thread_count (tests, abs 0, rel 0, subsets [all], exact_expected true) | cpu_math_mode quantity, reason, status (text); MERGE_SPEC AU1 row, v1.45, gate map row |

- No contract file changed in any other commit (`git log gate-P2b..HEAD -- orchestra/contracts` lists exactly these five).
- No existing abs, rel, threshold, subset, exact_expected, test path, gate, kind, suite or heavy flag was modified since
  gate-P2b. The only number added outside the D-073 approval is thread_count, from the human's D-091.
- The v1.45 thread_count quantity: abs 0, rel 0, metric exact, horizon one step (1200 s) from start_h000, both thread
  counts recorded, default child >= 2 threads (tolerances.yaml:2064-2096). D-091 asked for "P2.G2.1 per_step on a subset
  ... bitwise equal at NUMBA_NUM_THREADS = 1 and at the default" and left "new quantity or part of cpu_math_mode" to the
  architect. Consistent. The hard-coded test side equals it (session 1, 5.2).

### 6.2 Every re-freeze since gate-P2b

| manifest | commit | reason (decision) |
|---|---|---|
| tests/MANIFEST.sha256 | 353ca9ab | Phase 3 contract approved, stubs (D-073) |
| | 11d2110f | P3-T2 check.py E1-E6, MP1-MP6, harness tests (v1.37 E6 "re-frozen as usual"; D-071 (6), D-073) |
| | cbda5286 | P3-T4c/T4c2 freeze: new runloop / output suites, P3a tests, and the contract texts of D-079, D-088, D-090, D-091/D-092 (re-freeze deferred to one freeze: D-081) |
| | a5fa9f78 | D-093 (P3-T4d) |
| | 874363b8 | D-094 (P3-T4e) |
| tests/golden/MANIFEST.sha256 | c89e51da | F-O (D-076 (1)) and F-M (D-080); 20 lines added, none changed |
| | e2d49750 | F-A (D-082) |
| orchestra/bin/INFRA.sha256 | none | — |

Every re-freeze is traced to an approved decision. Between 61ce6ea3 and cbda5286 the tests manifest did not match the
contract files. That was a logged, deliberate deferral (D-081), and no P3 gate evidence comes from that window (the gate
evidence is at 08e5e565, item 7).

### 6.3 D-054 standing rule: were the conductor-approved clarifications pure?

D-054 (DECISIONS.md:590-595): "no change to any number, tolerance, gate or expected test outcome, and following KELP or an
existing contract convention".

| decision | what changed | judgement |
|---|---|---|
| D-076 (2) | F-O pclass import path (`parcels._core.particle.get_default_particle`) | pure |
| D-077 | F-M fixture self-checks (3) finite where status != 4, (4) bit-identical by bit pattern | pure: follows KELP (KELP writes NaN for NOT_RELEASED rows). Re-verified (8.3): all 24,000 non-finite lon/lat/z sit at status-4 cells, none elsewhere; no gated comparison reads them |
| D-081 | F-A level-5 values of T, S, V | pure (test data) |
| D-086, D-089 | test interpretations within the row texts (message contents, refused add leaves the set unchanged, ...) | pure; several are stricter |
| D-088 | SL8 (3) restated | pure: the old wording could not hold with SL2's queue order in SL8's own scenario; the new wording follows from I1 / SL2 / SL6 |
| D-090 | SC2 (1), SC4 (1): the expected pair at T = 0 written as (4, 0) / 60 NOT_RELEASED instead of F-E index 0 / 60 ALIVE; slot_stability text | substantively pure. I confirm the old text contradicts O3 (MERGE_SPEC.md:1742: the pair "after the last completed step, before the next step's release write and activation", queued -> (4, 0)), which the human approved (D-073), and SC1's T = 0 rule. No conforming implementation could meet the old text. But D-054's text says "no change to any ... expected test outcome", and D-090 had to add the word "attainable" (DECISIONS.md:1182) to fit. A written expected value changed. A6-1 (minor, process): list it for the human as exactly that, not as a pure wording fix |
| D-092 | v1.45 interpretations (1)-(4) | (2), (3) stricter; (4) a slip. (1) "a listed function that loses parallel=True is recorded, not reported": the human's D-091 says the set "must not add or remove" parallel=True; only adding is now test-enforced, removing is a brief rule. Serial code always satisfies M5, so no determinism risk, but removal would change G0.3 / G4.6 performance and the verbatim-KELP-copy property unnoticed by any gate. Today 5 of 5 carry it (P3-V kelpstep record, session 1 5.2). A6-2 (minor) |
| D-092 | gates.yaml P3a G2.1a note does not mention thread_count | cosmetic, deferred by D-092 to the next text pass. A6-3 (minor) |

D-093 and D-094 are not D-054 clarifications. They are test changes during BUILD (ORCHESTRA section 5); see item 4.

Item 6 conclusion: manifests OK. Every contract change and re-freeze traces to an approved decision. No tolerance number
or gate changed outside an approved decision. The only new number is thread_count (D-091, human). The clarifications are
pure in substance. D-090 stretches D-054's literal wording (A6-1).

## Item 7. Gate evidence

### 7.1 The P3-V records (scratchpad/evidence.py: imports tests/check.py and applies its own `reject_reason`)

| suite | results file (~/.orchestra-results/) | exit | outcomes | ids expected / got / missing / unexpected / dup | heavy | peak RSS MB |
|---|---|---|---|---|---|---|
| harness run 1 | harness/20261129T001534547321Z-08e5e56528-main.json | 1 | 60 passed, 1 failed | 61 / 61 / 0 / 0 / 0 | false | 1086 |
| harness run 2 | harness/20261129T001834181933Z-08e5e56528-main.json | 0 | 61 passed | 61 / 61 / 0 / 0 / 0 | false | 1086 |
| data | data/20261129T002059683536Z-08e5e56528-main.json | 0 | 35 passed | 35 / 35 / 0 / 0 / 0 | false | 1673 |
| mesh | mesh/20261129T002444975171Z-08e5e56528-main.json | 0 | 13 passed | 13 / 13 / 0 / 0 / 0 | false | 1268 |
| conversion | conversion/20261129T002511479708Z-08e5e56528-main.json | 0 | 183 passed | 183 / 183 / 0 / 0 / 0 | false | 3577 |
| wfield | wfield/20261129T002716728870Z-08e5e56528-main.json | 0 | 84 passed | 84 / 84 / 0 / 0 / 0 | false | 4740 |
| kelpstep | kelpstep/20261129T002953727974Z-08e5e56528-main.json | 0 | 174 passed | 174 / 174 / 0 / 0 / 0 | true | 8134 |
| output | output/20261129T010018040659Z-08e5e56528-main.json | 0 | 80 passed | 80 / 80 / 0 / 0 / 0 | true | 4616 |
| runloop | runloop/20261129T010654449532Z-08e5e56528-main.json | 0 | 102 passed | 102 / 102 / 0 / 0 / 0 | true | 5112 |

For every record:
- commit 08e5e56528, branch main, dirty False;
- tree_fp = tree_fp_end = e3b0c442...b855, the sha256 of empty input (no `git diff HEAD`, no untracked file);
- kexpr None; pytest_cmd `<suite dir> -p pytest_results -q -rfEs` (no selection);
- pytest_env only PYTEST_DISABLE_PLUGIN_AUTOLOAD=1; data_env all None;
- config_sha256 and the derived / golden manifest hashes equal the current ones;
- `reject_reason(record, "08e5e56528", "main", <empty fp>, ...)` returns None.
So the P3-V results are at a clean commit, with no recorded override, and with exactly the expected ids.

### 7.2 The conductor's gate files rest on the P3-V files

- ~/.orchestra-results/gates-P3a-08e5e56528.json: commit 08e5e56528, dirty false, tree_fp the empty hash. G0.1a and G0.6a
  rest on harness run 2. G1.1b rests on the conversion file. G2.1a, G2.2a and G2.3a rest on the kelpstep file. All PASS.
- ~/.orchestra-results/gates-P3-08e5e56528.json: same commit and fp. G3.1 and G3.3 rest on the runloop file; G3.2a and G3.2b
  on the output file; G3.2c is REPORT. All P gates PASS.
- Expected counts: G3.1 61 + G3.3 41 = 102; G3.2a 42 + G3.2b 38 = 80; G0.1a 6 + G0.6a 3 = 9; G1.1b 22; G2.1a 12 + G2.2a 14 +
  G2.3a 9 = 35. These equal the new ids of item 5.1.
- No results file in those suite directories is newer than the P3-V files, so the gates reused them (no re-run).
- At HEAD 3daccbe4 check.py would call these records "other commit" and would re-run every suite. 08e5e565..HEAD is
  documents only (item 6), so the gate result carries over. The gate tag should name 08e5e565 or state this.

### 7.3 Could `gates P3` / `gates P3a` pass on stale, partial, dirty or other-data evidence? (tests/check.py)

- Stale: no. Commit and branch must match (check.py:260), and so must tree_fp and tree_fp_end (:277).
- Partial: no.
  - An exitstatus other than 0 / 1, or an empty tests list, is rejected (:258, E3).
  - A frozen id that is absent is "missing", and an id that is not frozen is "unexpected" (:399-404). Both FAIL.
- Dirty: tree_fp covers the tracked diff and the untracked, non-ignored files (:96-103). No ignored file exists under src/,
  tests/, orchestra/ or oracle/ apart from __pycache__ (`git status --ignored`). However, a gate run on a dirty tree, with
  evidence made at the same dirty tree, can PASS: check.py only warns (:363-364) and records `dirty` in the gate JSON. That
  is by design ("the tree fingerprint decides"). The P3 / P3a gate files say dirty false. Observation.
- Other data: a set data variable is rejected (:275), and so is a different derived or golden MANIFEST file hash
  (:281-283). The gates do not check data content:
  - golden content is checked by verify_manifests (golden scope);
  - derived content is checked by the data suite (35/35 in P3-V).
  Both were done for this gate. Observation.
- Overrides that are neither recorded nor rejected (A7-1, minor):
  - ORCHESTRA_FORK_PACKAGE: orchestra/bin/pytest_results.py:17, 24-27. If the named package fails to import, the
    wrong-checkout check is silently skipped. The scratch-clone tests set it on purpose (p0lib.py:28).
  - ORCHESTRA_LOCKDIR: lock.py:24. A private lock directory defeats MP2.
  - ORCHESTRA_PIXI_ENV: orchestra/bin/run:16.
  - ORCHESTRA_RESULTS is recorded but not rejected.
  - Mitigation today:
    - with `-I`, `parcels` and `kelp` are not importable from .pixi/envs/default;
    - through orchestra/bin/run, `parcels` comes from /home/danliba/parcels-gpu/src/parcels/__init__.py
      (scratchpad/forkloc.py);
    - the heavy records say heavy true;
    - P3-V reports no ORCHESTRA_* overrides.
  - Recommendation: record these in the results JSON, and reject a run that has ORCHESTRA_FORK_PACKAGE or
    ORCHESTRA_LOCKDIR set.

### 7.4 VERIFY harness flake (harness run 1): cause and effect

Facts:
- Run 1 failed test_g01_results_written.py::test_selection_runs_are_not_evidence with "the gates re-run must drop
  PYTEST_ADDOPTS" (extra: failure_class assert).
- The test took 4.17 s in run 1 and 6.73 s in run 2. So it failed in a later iteration of the addopts loop (:164), which
  is consistent with the 4th value, `--lf`, as P3-V states.
- In the same iteration two assertions held:
  - :171: exactly two files, so `gates` did re-run;
  - :172: the gate passed.
- The failing assertion (:174) reads `results(tmp_path)[-1]`, i.e. the last file sorted by name (:55-56). The names start
  with the UTC wall-clock stamp (check.py:182-183).
- The gates' re-run cannot record PYTEST_ADDOPTS: run_suite removes it from the child env (DROP_FOR_GATES, check.py:109,
  184, 379) and records pytest_env from that env (:221). So the file sorted last was the selection run. Its stamp sorted
  after the re-run's stamp, which was written later.

Cause: this host's wall clock steps backwards. Measured during this audit:
- scratchpad/clockstep.py: steps of -1.39 to -1.42 s every ~32 s.
- scratchpad/clockslew.py: 70.0 s of CLOCK_MONOTONIC = 67.1 s of wall clock (ratio 0.958), with no slew between the steps.
- journalctl: systemd-resolved logs "Clock change detected" every ~31 s through 01:10-01:25 CET on 2026-11-29. Run 1 ran
  00:15:34-00:18:31 UTC = 01:15-01:18 CET, inside that window.
- journalctl: journald logs "Time jumped backwards" at 00:31, 02:38 and 03:03 CET.
- Time sync: the kernel runs with hv_utils.timesync_implicit=1, and systemd-timesyncd is active.
- Effect: the selection run and the gates re-run in the scratch clone start about a second apart. A -1.4 s step between
  them puts the re-run's stamp first.

Not the pytest cache, contrary to P3-V's suspicion:
- each test gets a fresh `git clone --shared` with a sparse checkout (tests/contract/conftest.py:112-133), so it has no
  .pytest_cache;
- no probe test fails before the `--lf` iteration (PROBE_FAIL is unset), so `--lf` has no last-failed set and runs
  everything;
- `--lf` is just the 4th iteration.

Effect on G0.1 / G0.1a:
- The test belongs to G0.1 (P0; gates.yaml:175-181), not to G0.1a (P3a lists only test_g01a_evidence.py; G0.6a only
  test_g06a_heavy_lock.py).
- The check logic it exercises worked in run 1: the re-run happened and the gate passed. The failure is a false FAIL of the
  test's own "newest file" lookup. This mechanism cannot make it falsely PASS.
- The same lookup is at :230/:235 (test_non_default_data_roots_are_not_evidence).
- The same clock weakens G0.6a slightly:
  - test_g06a_heavy_lock.py judges overlap "on recorded wall-clock intervals" (:7; the probe writes time.time() at :28,
    :31; asserts :104-111, :123);
  - a -1.4 s step inside a real overlap shorter than 1.4 s could hide it (false PASS), or could fake one;
  - mitigation: the main case also asserts the clock-free "waiting for machine lock" message (:107), and MP2's code is a
    plain flock around the pytest subprocess (lock.py:27-45, check.py:199-207), read and correct.
- check.py's own `latest_file` also orders by the name stamp (:296). Real suite runs last minutes, so two usable records
  started within 1.4 s are not a realistic case.

Severity: A7-2, minor. The flake does not weaken G0.1a, and the evidence-integrity logic is correct. Fix in Phase 4 at the
latest:
- order records by a monotonic sequence (e.g. an O_EXCL counter, or time_ns plus a per-directory sequence);
- use time.monotonic() (system-wide on Linux) in the G0.6a probe;
- or fix the host's time sync.

### 7.5 P3-T2's check.py evidence rules (G0.1a) and the heavy lock (G0.6a), against v1.37 (MERGE_SPEC.md:1674-1685)

- E1: `gates` applies `reject_reason` to its own fresh run (check.py:379-382). A rejected run FAILs with the reason
  (:385-390), and there is no re-run loop. Conforms.
- E2: one record per suite per invocation (:374-383). Conforms.
- E3: :258-259. Conforms.
- E4: evidence_file and exitstatus are stored and printed in every row (:384, :423). Conforms.
- E5: `stub-failures` (:432 ff.); see session 1, 5.1.
- E6: only tests/check.py (+162/-12) and tests/contract/conftest.py (+60) changed since gate-P2b (`git diff --stat`), and
  no gate or tolerance changed (item 6). Conforms.
- MP1: `is_heavy` (:139-143); unlisted suites get a WARNING (:146-156). Conforms.
- MP2: `held("machine", exclusive=heavy)` around the whole pytest subprocess; gpu after machine (:199-207). Conforms.
- MP4: `peak_rss_mb` via wait4 (:159-166); `heavy` recorded (:219); a WARNING above 1500 MB for non-heavy suites
  (:228-230). Conforms.
- MP6: the gates run suites sequentially. Conforms.
- Note on MP4: wait4's ru_maxrss is the largest single process among the child and its waited-for descendants, not their
  sum. Where a suite runs children while pytest stays resident (ck13_driver segments, the thread-count children, run-oracle
  children), the true concurrent footprint is larger than recorded. MP4's wording ("largest resident set of the pytest
  subprocess tree") admits this reading. A9-2, item 9.
- Note on flock: it gives a waiting exclusive request no priority, so a stream of shared runs can delay a heavy run
  (starvation, never overlap). Observation.

Item 7 conclusion:
- The gates P3a / P3 PASS rests on clean, complete, default-data evidence at 08e5e565 with exactly the frozen ids.
- check.py rejects stale, partial, selected and other-data runs as claimed.
- Issues: A7-1 (unrecorded overrides), A7-2 (wall-clock ordering, cause of the harness flake), both minor.

## Item 8. Fixture provenance and independence (F-O, F-M, F-A)

### 8.1 Built by unmodified stock Parcels / KELP in the oracle env

Checked now with scratchpad/record.py, which hashes every file against the wheel RECORD:
- .pixi/envs/oracle/.../parcels-4.0.4.dev7.dist-info:
  - direct_url: github.com/Parcels-code/Parcels.git, commit 6befcc7005014dd9e97f438137d4ef71a8b4770a;
  - 74 hashed files match, 0 differ or missing, 0 files under parcels/ outside RECORD.
- kelp_tracker-1.1.0.dist-info:
  - direct_url: github.com/CliDyn/kelp.git, commit e72e3b76f5463d13eb1ee9081c89236b6356ac91;
  - 59 files match, 0 differ, 0 extra.
- The commits equal those named in the three PROVENANCE.json files.
- This shows the installed code is unmodified now. It cannot prove the state at build time, but nothing suggests a change.

Producing scripts:
- The sha256 of the committed files equal the sha256 recorded in PROVENANCE.json: oracle/p3_parcels_schema.py ddf753c2,
  p3_common.py 4274d19d (same in all three), p3_kelp_multistep.py 2d525d9d, p2_common.py e1d5103b, p3_analytic_sphere.py
  b9788c54, p3_analytic_stock.py e411a405.
- They were untracked when run (git_status_of_scripts "??") and were committed unchanged.
- Every build ran as `lock.py machine --exclusive -- run-oracle python ...` (MP5).
- The fixture files are in the golden manifest; verify_manifests OK.

### 8.2 Self-checks re-done independently (scratchpad/fixcheck.py, fm_groups.py; numpy / netCDF4 / pyarrow only, no oracle code)

| check | result |
|---|---|
| F-A closed form | recomputed from release_set.txt and the SC5 text, in its stated order: lon, lon_m and fac are bit-identical to closed_form.npz; lat and z constant; t = 0..864000 s step 14400 |
| F-A self-check (1), KELP vs SC5 with fac | h max 5.363e-7 m, v 0, 3600 points, all finite (KELP vs λ_M: 61.37 m) |
| F-A self-check (6), stock float64 vs λ_M | h max 3.344e-7 m, v 0, 3660 rows; stock vs λ with fac: 61.37 m; stock_deletions.csv has the header only |
| F-M self-check (3) | 24,000 non-finite lon / lat / z, all at status-4 cells and only there |
| F-M self-check (4) | kelp_traj.nc and ~/oracle-scratch/p3_kelp_multistep/kelp_traj_run2.nc have the same sha256; every variable bit-identical |
| F-M (1), (5), (6) | as recorded (470 transitions on days 0-4; pairs (1,0), (3,1), (4,0); 200 interior stay (1,0)). Not re-derived; the fork's SC3 (5) counts equal them day by day (G3.2c section 2) |
| F-O (1)-(3) | as recorded (fields, 7 row groups, stock commit). Not re-derived; G3.2a stock_reader / schema tests pass against it |

Documentation nits (A8-1, minor):
- F-A PROVENANCE.json config.closed_form reads "lon(t) = lon0 + t u0 / (M cos(lat0 D2R))". That is λ_M, without fac.
  oracle/p3_analytic_sphere.py:358 writes it, although the file holds both forms.
- config.forcing says "u0 = float32(0.1) at every face and level", but level 5 is land. The note at :154 is correct.
- Text only.

### 8.3 OPEN-47 option (2) (D-078) and what independent evidence remains

- The G3.2b gate (SC4 (2)) compares the fork's float64 state with the closed form with fac. The closed form is arithmetic
  from the SC5 text, not KELP output. By design (R-010, accepted) it encodes KELP's scheme: fac comes from KELP's M against
  NEMO's ra. Fork: h max 5.36e-7 m, v 0 (G3.2c section 4).
- Independent (non-KELP) evidence that remains:
  - (a) stock Parcels in float64 matches λ_M to 3.3e-7 m. A code other than KELP thereby confirms the M·cos φ part, the
    time integration, constant z at all five wet levels and the partial bottom cell as a location (A7-1 of the P2 audit);
  - (b) fork vs stock is 61.37 m max, exactly the fac effect (reported);
  - (c) SC4 (1) counts against stock cover all 60 ids;
  - (d) p3_analytic_sphere.py writes the F-A mesh with netCDF4 only (its header, :8), not with tools/make_kelp_mesh.py. So
    F-A is outside R-001's common mode.
- What stays KELP-only:
  - the metric factor itself (0.0710 %): accepted, not validated;
  - F-M, F-E and every Peru case run on the adapter-derived Peru mesh and compare with KELP (R-001 common mode, open);
  - R-011 (stock deletes in the stretched deepest Peru cells): F-A no longer exercises it (level 5 is land) and no P3
    test measures it on Peru. It stays open.

### 8.4 The conductor's G3.2c report (orchestra/reports/P3-G3.2c-reported.md) against the results

- Every number in sections 1-5 equals the output record's "extra" (output/20261129T010018040659Z-08e5e56528-main.json),
  rounded as printed: the per-group F-M h / v median, p95, max and n; the transitions; the SC2 counts {(1,0): 38, (3,1): 68,
  (3,2): 2}; 51 / 60 seen 68 / 2 times; 108 points at 0.0; 428 rows; the F-A rows; the RSS figures.
- The reading "the F-M h separations up to 0.42 m are float32 output rounding (half a float32 ulp of a longitude near
  80 W)" is confirmed, more strongly than stated:
  - I rounded KELP's own float64 lon, lat, z (kelp_traj.nc, the 96,000 status != 4 points) to float32 and computed h, v
    per group with the P2 definition;
  - every median, p95 and max for h and v, in all seven groups, equals the reported value exactly (largest difference
    0.0; scratchpad/fm_groups.py);
  - so the file's x, y and z are the float32 rounding of KELP's values. The report's "every written position equals KELP's
    float32 value" rests on the x count (n_x_equal_float32_kelp) only; this recomputation covers y and z too.
- The bound:
  - all Peru longitudes (-101.0 .. -70.1) lie in the float32 binade [64, 128), whose ulp is 2^-17 deg = 7.63e-6 deg;
  - half an ulp × M is 0.4239 m at the equator;
  - the largest separation, 0.42372 m (edge_N), lies at lon -81.15, lat +0.70, where the longitude error is 0.49998 ulp;
  - v max 2.44e-4 m (bottom group) is half an ulp of z in [4096, 8192) m (z max 5647 m).
- These separations do not grow with time.

Item 8 conclusion:
- The fixtures were built by unmodified stock / KELP code through the oracle wrapper, with self-checks as claimed. I
  re-derived the gated closed form and four self-checks.
- The independent witness for G3.2b is stock Parcels on λ_M (and the mesh is not adapter-built). The KELP-specific metric
  factor remains accepted, not validated (R-010).
- Issues: A8-1 (minor, provenance text).

## Item 9. Memory, risk and long-horizon notes

### 9.1 Peak RSS (MB) from the results records (scratchpad/rss.py)

| suite | heavy flag | P3-V (08e5e565) | earlier full runs | comment |
|---|---|---|---|---|
| harness | false | 1086 | 1086 | fine |
| data | false | 1673 | 1673 | above 1500 |
| mesh | false | 1268 | 1267 | fine |
| conversion | false | 3577 | 3470-3584 | above 1500 |
| wfield | false | 4740 | 4639-4968 | above 1500 |
| kelpstep | true | 8134 | 6844-6857 (cbda5286, a19d7c4a), 8800 (a5fa9f78) | rises by 1.3-2.0 GB after the P3-B2a merge (7409206b) |
| runloop | true | 5112 | 6403-6504 on stubs, 5118 at 874363b8 | the "6.4 GB" of STATUS is the stub run |
| output | true | 4616 | 6227-6564 on stubs, 4616 at a5fa9f78 | fine |

Host:
- 11,964 MB RAM and 3,072 MB swap (`free -m`); 6 CPUs.
- The planned swap after the WSL restart was 8 GB. The conductor found 3 GB and told the human (STATUS.md:542).

### 9.2 Is this a gate-evidence risk (G0.6a)?

- Integrity: no.
  - An OOM-killed run has a negative exitstatus or an incomplete tests list, and is rejected (check.py:258).
  - A run that loses ids FAILs.
  - So memory cannot make a gate PASS wrongly.
- Availability and reproducibility: yes, a real risk on this host.
  - Non-heavy suites share the machine lock (MP2). conversion (3.6 GB), wfield (5.0 GB), data (1.7 GB) and harness
    (1.1 GB) may run together: 11.4 GB against 12.0 GB RAM and 3 GB swap.
  - A Phase 2 OOM kill is the precedent (STATUS.md:320).
  - kelpstep alone leaves about 3 GB.
  - The recorded peaks understate the concurrent footprint of suites with children (7.5).
- G0.6a tests the lock behaviour for flagged suites, and it passes. But the flags in gates.yaml `suites` (conversion and
  wfield heavy false) contradict the measured peaks, and MP1's premise "Not heavy: ... conversion, wfield"
  (MERGE_SPEC.md:1674) no longer holds.
- Changing a flag is a contract change for the human (MP4). The conductor has listed it (G3.2c report section 5).
- A9-1 (minor). Recommendation: at the next contract step, flag conversion and wfield heavy. Neither starts check.py, so
  MP3 holds. Also restore the planned swap.
- A9-2 (minor): peak_rss_mb is a single-process maximum (7.5). For heavy-suite decisions in Phase 4, also record a tree sum
  (e.g. sampling /proc, or a cgroup's memory.peak).

### 9.3 Risks and notes for Phase 4

- N9-1 (observation): the kelpstep peak rose 1.3-2.0 GB between a19d7c4a (6844 MB) and a5fa9f78 / 08e5e565 (8800 / 8134 MB).
  P3-B2a merged in between, and no report explains the rise. Profile it before the GPU work: the CPU path stays the parity
  reference, and the G4.4 budget is tight.
- R-009 (knife-edge):
  - F-E through execute ends with (3, 2) count 2 (extra of test_sc2_2: {"1,0": 38, "3,1": 68, "3,2": 2}), and a user kernel
    saw state 60 in exactly 2 cases;
  - the GPU math mode must reproduce both;
  - the Phase 4 contract must say how codes are compared on them (Phase 4 input 4). Still open.
- R-010 (metric factor):
  - fork vs stock is 61.37 m max after 10 days at 0.1 m/s;
  - the bias is 0.0710 % of the path length, so it grows linearly with horizon and speed;
  - e.g. 180 days at 0.3 m/s is a path of about 4,700 km and a bias of about 3.3 km against stock's scheme (fac² - 1 = 0.142 %
    against a consistent sphere);
  - accepted as a KELP property, kept by bit-identity;
  - every Phase 4/5 comparison with stock or another model must state it; the G4.1 reference stays the Phase 2/3 CPU build.
- R-011: open and unmeasured on Peru (8.3). Any G4.6 or stock comparison near the Peru floor (mbathy = 49 columns) will
  show stock deletions (code 60) that the fork does not make.
- D-083 / P3-P1 (startup profile):
  - the "173 s" is N-independent per-step Python record blending, about 160 s of the 195 s execute per 10 days at 1k, i.e.
    about 16 s per simulated day;
  - a 180-day CPU reference run therefore spends about 48 min blending alone;
  - D-084 forbids porting the blend to the GPU. The CPU parity path keeps this cost until it is compiled (D-083).
- Long horizons and real data (no defect at Phase 3 scale):
  - per-step id->slot lookup O(N log N) (_run.py:1058-1063), np.isin against the queue at every write (_io.py:197), and a
    queue copy at every release write (_run.py:976). With 4.46 M ids queued over a season these become per-step costs
    (session 1 notes);
  - capacity is fixed for a set's life and read from the checkpoint on resume. A season run must size
    PARCELS_KELP_CAPACITY for peak ACTIVE plus the RETIRED backlog before its first call; there is no growth path (by
    design: ValueError, never a silent drop);
  - thread independence is measured on one step only (session 1, 5.2);
  - resume verifies the mesh only (A3-2);
  - output float32 rounding is bounded (8.4) and does not accumulate.
- N9-2 (Phase 4 measurement note): on this host the wall clock advances 4.2 % slower than CLOCK_MONOTONIC (steps of
  -1.4 s every ~32 s; 7.4).
  - bench/worker.py:27-56 and bench/bench.py:92-98 time with time.time(), which feeds the G0.3 baselines, P3-P1 and later
    G4.x;
  - check.py's elapsed_s (:196-208) and the G0.1 60 s limit (test_g01_timing.py:24-26, 39-51) also use time.time(). Their
    margin is wide: warm harness 27.2 s, data 10.5 s, mesh 4.8 s;
  - which clock is right was not established here (NTP-synchronised wall clock against Hyper-V's TSC page);
  - before G4.4 / G4.6 numbers are taken, fix the host's time sync or record both clocks: 4 % is the size of some of the
    comparisons.

## Item 10. Process deviations (judged, not fixed)

| deviation | evidence | judgement |
|---|---|---|
| P3-T2's final message lost (one-week pause); report reconstructed by the conductor | P3-T2-test-engineer.md:3-5; STATUS.md:443 | Marked as reconstructed. The substance (check.py E1-E6, MP1-MP6, harness tests) is in git (11d2110f), audited from the code (7.5) and the stub records (5.1). Acceptable |
| P3-T3b's final message and its F-M rebuild lost | STATUS.md:443; D-078 | Redone as P3-T3c (D-080). F-M self-checks re-verified here (8.2). No effect |
| P3-T4c session died; P3-T4c2 resumed; report partly reconstructed from disk | P3-T4c-test-engineer.md:3-5; STATUS.md:493-496 | Its stub records are the E5 evidence (A5-2). The D-091 stub run ("4 of 6 fail") has no results file (A5-1), covered by mutation M5 (session 1). Acceptable |
| P3-T1a cut off by the usage limit | STATUS.md:396 | The contract was completed and approved by the human (D-073). No effect |
| WSL restart: 12 GB RAM; swap planned at 8 GB, actually 3 GB | STATUS.md:515-542; `free -m` | Clean stop (nothing running, no locks held). The shortfall was told to the human. It matters for 9.2 |
| Test fixes during BUILD (D-093, D-094) | item 4 | Conductor approvals under ORCHESTRA section 5. Contract unchanged, no loosening. Awaiting the human's ratification |
| P3-B3 not spawned | STATUS.md:532-534 ("spawn only if any of these still fail") | The written rule was followed: every suite passes at 08e5e565 (7.1). No deviation |
| Stale worktrees removed at the human's request | STATUS.md:546-548; `git worktree list`; `git branch --no-merged main` | Three were removed. The P3-B2b worktree .claude/worktrees/agent-a8e498f5c01b3a8ea remains (locked, at ffda82ff, merged). Eight worktree-agent-* branches remain, all merged into main. A10-1 (minor, housekeeping for the human) |
| Co-Authored-By trailers, gate-P2b..HEAD | `git log` (28 commits) | None. Author danliba only; no agent trailer or "generated with" line. Conforms to CLAUDE.md:9 |
| Gates run before the audit | P3-V report; gate files | Justified: evidence must match a commit, and the audit adds orchestra-only commits. 08e5e565..HEAD verified documents-only (item 6) |
| Conductor approvals awaiting the human's ratification | DECISIONS.md | D-076, D-077, D-080, D-081, D-082, D-083, D-086, D-088, D-089, D-090 (see A6-1), D-092 (see A6-2), D-093, D-094 |
| This audit (session 2) wrote the report once, after items 6-10, not after each item (brief, TURN DISCIPLINE) | — | Deviation in the audit's own process; no effect on content |

## Full issue list (sessions 1 and 2)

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
| A5-1 | minor | 5 | 34 P3a tests never failed in a results record; can-fail shown by self-tests and by this audit's mutations M1-M10 (conversion AU7 now mutated: M10) | 5.1, 5.4, session 2 cross-references |
| A5-2 | minor | 5 | runloop / output stub records ran on untracked test files before the freeze; not tied to frozen bytes by git | runloop/20261128T190744040349Z-37bd046b15-main.json (tree_fp != tree_fp_end) |
| A5-3 | minor | 5 | fsync of the checkpoint not tested (not portably testable) | test_g33_checkpoint_file.py:234-252 |
| A6-1 | minor | 6 | D-090 changed the written T = 0 expected pair of SC2 (1) / SC4 (1) under D-054; substantively pure (old text contradicted O3), but D-054's text needed the qualifier "attainable"; ratify it as an expected-value text change | DECISIONS.md:1163-1185; MERGE_SPEC.md:1742 (O3) |
| A6-2 | minor | 6 | D-092 (1): removing parallel=True from a listed function is not test-enforced (D-091 "must not add or remove"); 5 of 5 carry it today | DECISIONS.md:1289-1290, 1304-1305, 1315; kelpstep/20261129T002953727974Z-08e5e56528-main.json |
| A6-3 | minor | 6 | gates.yaml P3a G2.1a note does not mention the v1.45 thread_count quantity (cosmetic, deferred by D-092) | DECISIONS.md:1320 |
| A7-1 | minor | 7 | ORCHESTRA_FORK_PACKAGE (skips the wrong-checkout check on import failure), ORCHESTRA_LOCKDIR, ORCHESTRA_PIXI_ENV neither recorded nor rejected; ORCHESTRA_RESULTS recorded, not rejected | orchestra/bin/pytest_results.py:17-27; lock.py:24; orchestra/bin/run:16; check.py:108, 256-284 |
| A7-2 | minor | 7 | the host's wall clock steps back ~1.4 s every ~32 s: cause of the harness run-1 flake (newest-by-name lookup); G0.6a overlap judged on wall-clock intervals; check.py orders evidence by the name stamp | harness/20261129T001534547321Z-08e5e56528-main.json; test_g01_results_written.py:55-56, 164-176, 230-235; test_g06a_heavy_lock.py:7, 28-31, 104-123; check.py:182-183, 296; journalctl; scratchpad/clockstep.py |
| A8-1 | minor | 8 | F-A PROVENANCE.json config.closed_form shows λ_M (no fac); config.forcing says "every level" although level 5 is land | ~/data/golden/p3/analytic_sphere/PROVENANCE.json; oracle/p3_analytic_sphere.py:358 |
| A9-1 | minor | 9 | non-heavy conversion (3.6 GB), wfield (5.0 GB), data (1.7 GB) exceed the 1500 MB limit and can overlap under the shared lock on a 12 GB + 3 GB-swap host; integrity safe (E3), availability not; flag change is the human's | P3-V records; gates.yaml suites; MERGE_SPEC.md:1674; STATUS.md:320, 542 |
| A9-2 | minor | 9 | peak_rss_mb is the largest single process (wait4), not the concurrent tree footprint of suites with children | check.py:159-166 |
| A10-1 | minor | 10 | the P3-B2b worktree (locked) and eight merged worktree-agent-* branches remain | `git worktree list`; `git branch` |
| N9-1 | observation | 9 | kelpstep peak +1.3-2.0 GB after the P3-B2a merge, unexplained; profile before Phase 4 | kelpstep records a19d7c4a (6844), a5fa9f78 (8800), 08e5e565 (8134) |
| N9-2 | observation | 9 | wall clock vs CLOCK_MONOTONIC differ by 4.2 % on this host; benchmarks and G0.1 time with time.time() | bench/worker.py:27-56; bench/bench.py:92-98; scratchpad/clockslew.py |

No blocker and no major issue. No frozen-test change loosened a check. No tolerance, gate or expected id changed outside an
approved decision. No tolerance is loosened through code. No float64 leak or GPU math-mode question arises in Phase 3 (no
GPU code; every P3 / P3a gate is gpu false). The fork is imported from this checkout.

## Verdict

PASS-WITH-ISSUES.

- `check.py gates P3a` and `gates P3` PASS. Both rest on clean evidence at 08e5e565 (dirty false, empty tree fingerprint,
  no selection, default data), with exactly the frozen ids (102 runloop, 80 output, 174 kelpstep, 183 conversion, 61
  harness).
- The implementation conforms to SL1-SL12, R30 / R31, K3-K8, O1-O14, SC1-SC7 and CK1-CK13 (items 1-3).
- The frozen-test changes are stricter or equivalent (item 4).
- Ten planted defects were caught (item 5).
- The contract history is fully traced (item 6).
- The fixtures come from unmodified stock Parcels / KELP and their self-checks re-derive (item 8).
- G3.2c's numbers equal the results, and its float32 reading is exact (8.4).
- Every issue is minor (20) or an observation (2). None needs fixing before the Phase 3 gate. For the human at the
  checkpoint:
  - A6-1, A6-2: ratification wording;
  - A9-1: heavy flags and swap;
  - A7-2 / N9-2: host clock, before Phase 4 timing work.
