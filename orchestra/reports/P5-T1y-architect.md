# P5-T1y contract rule for a reader thread that does not leave (D-213) — architect (opus)
Brief: briefs/P5-T1y-architect-stuck-reader.md · Worktree branch: none (main checkout) · Commits: conductor

## Result
PASS: D-213 is written into RT4 and CX5 as dated notes, with a new section v1.80 (RL1-RL8, tests T1-T4, OPEN-117 / OPEN-118 pending human) and the gate P5a G4.2e. The interfaces stub is proposed below and was not edited.

## What changed
- orchestra/contracts/MERGE_SPEC.md
  - v1.50 RT4: dated note (vi)-(viii), "the end of the reader thread". The join bound is 120 s. A timeout gives an ERROR record on the `parcels` logger, the same text on stderr, and an entry in a process-wide registry. The check, the GPU entry points, the closers and interpreter exit act on that registry. Nothing else changes (RT7). The test-idea cell gains a dated sentence (T1, T2). The old text is kept.
  - v1.53 CX5: dated note, "no close over a reader thread". Every closer calls `ensure_reader_threads_stopped()` after its own `gc.collect()` and before `numba.cuda.close()`, outside any try / except, and does not close if the call raises. The library still never closes. A process that exits with a stuck thread ends with status 70. The test-idea cell gains a dated addition (T1, T3).
  - v1.78 gate map: dated note that P5a now holds G4.2e.
  - New section v1.80 at the end of the file:
    - RL1: the registry.
    - RL2: the finalizer join and the ERROR text E1.
    - RL3: the check (name, module, signature, RuntimeError, message E2).
    - RL4: the closers, listed.
    - RL5: GPU entry points refuse new work while a thread is stuck.
    - RL6: interpreter exit (stderr text E3, `os._exit(70)`).
    - RL7: the fork's close-path wrappers refuse a close (depends on OPEN-117).
    - RL8: interface, BUILD and order (D-205).
    - Also in v1.80: tests T1-T4, the test map row, frozen-test changes, and OPEN-117 / OPEN-118.
  - Header status sentence and change-log entry.
- orchestra/contracts/gates.yaml: new gate P5a G4.2e (kind P, suite gpu, gpu true, tests `tests/contract/gpu/test_g42e_reader_lifetime.py`, no report). Also its note and comment, a P5a comment line, the header status line and a change-log entry. No existing gate, kind, suite, flag, test id or note changed.
- Not touched: tolerances.yaml, interfaces.py, src/, tests/, DECISIONS.md.

### Answers to the brief's items (where they stand)
1. **Finalizer on timeout (RL2).** On a timeout the finalizer does three things:
   - It logs one ERROR record on the `parcels` logger, never a WARNING, and writes the same text to stderr (flushed). Text E1: `KELP reader thread 'parcels-kelp-prefetch' (ident <ident>) of GPU set <n> did not leave within 120 s at the end of the set's life; it may still write into the set's pinned staging buffers, so the CUDA context must not be closed in this process (MERGE_SPEC v1.50 RT4, v1.53 CX5; D-213)`.
   - It marks the thread as stuck in the process-wide registry (RL1). The set is identified by a per-process serial number, "GPU set n".
   - It returns without raising.
2. **The check (RL3).**
   - Name and module: `ensure_reader_threads_stopped() -> None`, a contract name of `parcels.gpu.device.interfaces`, bound to `parcels.gpu.device._device`.
   - Behaviour:
     - If any thread is stuck, it raises at once.
     - Otherwise it asks every live reader thread to leave and joins them all within one shared 120 s deadline. Any thread still alive at the deadline becomes stuck, and the call raises.
     - Otherwise it returns None.
   - Exception: `RuntimeError`, message E2: `KELP reader thread not stopped: <entries>; numba.cuda.close() and new GPU work are refused in this process (MERGE_SPEC v1.50 RT4, v1.53 CX5; D-213)`.
   - It needs no CUDA (CX1).
   - Who calls it (RL4): the gpu and stream session fixtures, `_gpulib.release_parent_context`, `test_g44_soa.py` l. 223 and `g44a_child.py` l. 86. src/ has no closer. Under OPEN-117 (a), the fork's `Device.reset` / `Context.reset` wrappers also call it (RL7).
   - Library entry points (RL5): the setup of a new GPU set (K3 GPU branch, RD2) and every execute call of a GPU set raise the same error while a thread is stuck. The check comes before any allocation. Two reasons: the finalizer cannot raise into a caller, and RT4 forbids concurrent reads of one netCDF / HDF5 file.
   - Not checked: `ensure_live_context` and the CPU path.
3. **Interpreter exit (RL6).** An exit handler joins any registered live threads, bounded. If a stuck thread is still alive, it writes E3 to stderr, flushes, and calls `os._exit(70)`; the context is not closed.
   - Why 70: it is EX_SOFTWARE, and it is distinct from pytest's statuses 0-5 and from Python's 1.
   - Why `os._exit`: an exit handler cannot set the status any other way, and a normal teardown could unmap the pinned memory while the thread still writes into it.
   - Cost: exit handlers registered earlier are skipped. No KELP output is lost, because files are complete when execute returns (AO4).
4. **Tests (gate G4.2e, file `test_g42e_reader_lifetime.py`, suite gpu).**
   - How the reader is made to block: the test wraps `parcels.gpu.device._device.read_record_host`, the RT4 (iii) seam that RT4 / RT6 tests already use, so that record 3's read waits on an event that is never set. RR4's protocol requests record 3 at step 72 and first needs it at step 144, so both execute calls return. No library instrumentation and no logging fixture (D-211). I considered a fake `ds` and rejected it: no public seam passes a test dataset to the GPU reader.
   - T1 (child process): checks the ERROR record and that there is no WARNING, the single live thread, the check's RuntimeError, the refused close with the context still live (OPEN-117 (a) only), the refused new set with the ledger unchanged, and return code 70 with E3 on stderr.
   - T2: calling the check between and after execute calls returns None, and results are bitwise equal to the default run (RT7).
   - T3: an AST scan of the closers.
   - T4: the check works without CUDA.
   - On today's code T1, T2 and T4 fail with AttributeError (no stub yet) and T3 fails naming the five closers.
   - Stub: one new contract name plus two unbound constants (diff below). It lands in the same commit as its implementation, never before, because a stub without its implementation breaks `import parcels` (D-205). The fixture edits and tests reach main with or after that commit.

### Proposed stub (src/parcels/gpu/device/interfaces.py; apply with the amended P5-B4, D-205)
I wrote the diff against main 2d9b3409 from the file as read. It has not been run through `git apply --check`, because I had no Bash.
```diff
--- a/src/parcels/gpu/device/interfaces.py
+++ b/src/parcels/gpu/device/interfaces.py
@@ -39,6 +39,11 @@
   ``_CONTRACT_NAMES`` (so 11 names) and bound by DM6 like the others. It makes no CUDA call and this file imports
   nothing new (its annotations are strings, ``from __future__ import annotations``), so DM6 / CX1 hold. No other
   signature, field, default or binding-block statement changed.
+- 2026-12-11 P5-T1y architect, reason D-213 (human): new contract name ``ensure_reader_threads_stopped() -> None``,
+  the closers' check (MERGE_SPEC v1.80 RL3, RL4; v1.50 RT4 (vi)-(viii), v1.53 CX5), appended to ``_CONTRACT_NAMES``
+  (so 12 names) and bound by DM6 like the others; unbound constants ``READER_JOIN_TIMEOUT_S`` (120.0 s) and
+  ``READER_EXIT_STATUS`` (70). Committed together with its implementation (D-205). No CUDA import (CX1); no other
+  signature, field, default or binding-block statement changed.
 
 Import rule (v1.47 DM6, v1.53 CX1): neither this file nor ``parcels.gpu.device._device`` imports ``numba.cuda`` or
 ``parcels.gpu.cuda`` at module level; ``_device`` imports them lazily, inside functions that run only on the GPU path.
@@ -66,6 +71,11 @@
 #: Ring depth if it fits the budget, and the minimum (v1.19 B4; v1.51 AS2). Not bound.
 RING_DEPTH: int = 4
 RING_DEPTH_MIN: int = 3
+#: Bound of the join of a reader thread ``parcels-kelp-prefetch`` at the end of its set's life, in
+#: ``ensure_reader_threads_stopped`` and at interpreter exit, s (MERGE_SPEC v1.80 RL2, RL3, RL6; D-212, D-213). Not bound.
+READER_JOIN_TIMEOUT_S: float = 120.0
+#: Exit status of a process that ends with a stuck reader thread (MERGE_SPEC v1.80 RL6; D-213). Not bound.
+READER_EXIT_STATUS: int = 70
 
 
 def resolve_device(environ: Mapping[str, str] | None = None) -> str:
@@ -290,6 +300,25 @@
     raise NotImplementedError
 
 
+def ensure_reader_threads_stopped() -> None:
+    """The closers' check: raise if a reader thread may still write into pinned staging memory (MERGE_SPEC v1.80
+    RL3, RL4; v1.50 RT4 (vi)-(viii), v1.53 CX5; D-213 (human); added 2026-12-11, P5-T1y). Every function that calls
+    ``numba.cuda.close()`` calls this first, outside any try / except, and does not close if it raises. Pure host
+    code: no CUDA call, no CUDA import (v1.53 CX1); call it on the main thread, outside an execute call (CX3).
+
+    (1) If a reader thread ``parcels-kelp-prefetch`` of this process is stuck (a join of at most
+    READER_JOIN_TIMEOUT_S = 120 s ended with it alive: at the end of its set's life, in this function or at exit),
+    raise at once. (2) Else ask every reader thread still alive to leave (a read in flight and queued reads complete
+    first; a live set starts a new reader thread at its next execute call, so results do not change) and join them
+    within one deadline of READER_JOIN_TIMEOUT_S; a thread alive at the deadline becomes stuck (one ERROR record on
+    the ``parcels`` logger and the same text on stderr) and the call raises. (3) Else return None.
+    Raises RuntimeError: "KELP reader thread not stopped: <entries>; numba.cuda.close() and new GPU work are refused
+    in this process (MERGE_SPEC v1.50 RT4, v1.53 CX5; D-213)", each entry "'parcels-kelp-prefetch' (ident <ident>)
+    of GPU set <n> did not leave within 120 s and is still alive" (or "... and has left since", MERGE_SPEC
+    OPEN-118), entries joined by "; "."""
+    raise NotImplementedError
+
+
 # ============================================================================================= implementation binding
 # MERGE_SPEC v1.8 "Implementation modules and binding" (rule), v1.27, v1.47 DM6 (this file). Added 2026-11-29
 # (P4-T1a-resume architect, D-099; contract v1, approved 2026-11-29 (D-104)). Part of the contract (architect); keep
@@ -305,6 +334,8 @@
     "LaunchStats", "kelp_launch_stats", "season_capacity",
     # next line added 2026-11-29, P4-T4g, OPEN-70 (a), D-126 (v1.50 RT4, the reader hook)
     "read_record_host",
+    # next line added 2026-12-11, P5-T1y, reason D-213 (v1.80 RL3, the closers' check); committed with its implementation (D-205)
+    "ensure_reader_threads_stopped",
 )
 _IMPLEMENTATION_MODULE = "parcels.gpu.device._device"
 
```
I suggest the conductor archives it as orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff, as was done for P5-T1x.

### Proposed DECISIONS entry (for the conductor to record; the brief does not let me write DECISIONS.md)
"D-2xx 2026-12-11 P5-T1y: D-213 written into RT4 / CX5 and v1.80; OPEN-117, OPEN-118 to the human (architect)."
- RT4 (vi)-(viii) and CX5 are written as dated notes, with v1.80 RL1-RL8.
- One new contract name, `ensure_reader_threads_stopped`. Its stub goes in with the amended P5-B4 (D-205).
- New gate P5a G4.2e (gpu suite, `test_g42e_reader_lifetime.py`, T1-T4).
- OPEN-117 (the close-path wrappers refuse a close; recommended (a)) and OPEN-118 (what a timeout leaves once the thread has left; recommended (c)) are pending the human.
- Three frozen closers beyond the two fixtures need the one-line check, for the conductor's approval: `_gpulib.release_parent_context`, `test_g44_soa.py` l. 223 and `g44a_child.py` l. 86.

## Tests
None run: I had no Bash. I could not run a YAML parse of gates.yaml, `git diff main...d3e9c914` or `git apply --check` of the stub. Instead I read P5-B4's change directly from its worktree, `.claude/worktrees/agent-a9767fae1b5653e2b/src/parcels/gpu/device/_device.py`. I assumed that worktree is at d3e9c914, because its code matches the P5-B4 report, but I could not confirm it with git.

## Attempts
1 of 1.

## Contract issues
1. **OPEN-117, pending human:** whether the fork's `Device.reset` / `Context.reset` wrappers (`_context.py`, owned by numerics) also refuse a close.
   - Recommended (a): it makes "never close anyway" hold for every close in the process.
   - Risk: numba pops the thread's context stack before calling `Device.reset`. T1's probe allocation after the refused close must show the context is still usable. If it does not, the engineer stops and reports.
2. **OPEN-118, pending human:** what a timeout leaves behind once the thread has left.
   - Recommended (c): the failure stays for the rest of the process, and the process exits with status 70 even if the late thread has left.
   - The rows are already written as (c). Option (b) changes only RL6 (3); option (a) changes RL1, RL3 (1), RL5 and RL6 (3).
3. **T2 has no tolerance entry of its own.** It cites RT7's bitwise metric (P4.G4.2 prefetch_determinism). If the conductor wants a P5a entry, that needs a separate tolerances task (abs 0, rel 0, horizon 108 steps).
4. **Frozen-file edits beyond the brief.** RL4's closer list goes beyond D-213's "session fixtures": it adds `_gpulib.release_parent_context`, `test_g44_soa.py` l. 223 and `g44a_child.py` l. 86. These are frozen-file edits that need conductor approval (section 5); without them T3 fails.
5. **Ordering.** Because P5a now holds G4.2e, any merge that needs `gates P5a` to pass needs the amended B4 and the new test in main first. PW10 is one of these (D-211). This matches the existing chain D-210 → B4.

## Out of scope, noticed
- With a stuck thread, the session fixture's `gc.collect()` runs the finalizer's 120 s join before the check raises, so a failing teardown takes about 2 minutes longer.
- P5-B4's `end_execute` is not visibly called when an execute call raises. RL6 (1) lets such an idle thread leave at exit, and RL3 (2) does the same at a closer, so this causes no spurious status 70.
- I do not know which status check.py's E3 reads: pytest's session exit status or the process return code. Either way a suite run that ends with status 70 is not a clean pass.

## Cost
244,998 tokens, 73 tool uses, 1,005 s (agent usage as returned).

---

# P5-T1z
Record OPEN-117 (a) with its condition and OPEN-118 (c) (D-216), architect (opus).
Brief: briefs/P5-T1z-architect-open117-118.md. Worktree branch: none (main checkout). Commits: conductor.

## Result
PASS. Both decisions are recorded in MERGE_SPEC v1.80, dated "2026-12-11, P5-T1z, reason D-216", with the old text kept as "was".
- The human's condition is in RL7 as items (1)-(8), with a fixed docstring text W1.
- T1 and T3 are extended, and there is a new test T5 that checks the wrappers without a reader thread.
- gates.yaml: only the G4.2e note and its comments changed. The archived stub diff needs no change.

## What changed
- orchestra/contracts/MERGE_SPEC.md
  - **v1.80 status:** the status sentence, the open-items paragraph, and the OPEN-117 / OPEN-118 cells now say decided (D-216).
  - **RL1 and RL6 (3):** OPEN-118 (c) is recorded. The text stays as written.
  - **RL7:** the status is now decided (a). It is built by P5-B5 (numerics-engineer) on top of P5-B4b. The dated condition has eight items:
    1. **Where the check goes.** In each wrapper, the call of `ensure_reader_threads_stopped()` is the first statement after its lazy import. It sits directly in the wrapper's body, not inside a `try`, `with` or `if`. In the `Context.reset` wrapper it comes before `_drop_launch_configurations()`. In the `Device.reset` wrapper it comes before the read of `primary_context`.
    2. **If the check raises,** nothing else in the wrapper runs: no original reset, no launch-cache clear, no `_HOOK["resets"]` increment, no library rebind, no queue retire.
    3. **If the check returns None,** the wrapper is exactly as before. AC3 and G4.4a do not change.
    4. **"Alive or stuck" is decided by the check (RL3).** That includes the check's bounded join of a thread that is alive but not stuck.
    5. **`Device.reset` needs its own check.** I read numba-cuda 0.30.4 `cudadrv/driver.py:687`: `Device.reset` calls `primary_context.reset()` inside a `try`, and its `finally` calls `cuDevicePrimaryCtxReset`. So if only the nested `Context.reset` refused, the context would still be destroyed.
    6. **The context-stack pop is numba's, not the wrapper's.** `devices.py` `_Runtime.reset` pops the stack before it calls `Device.reset`.
    7. **These stay unchanged:** the install, `_parcels_hook`, `__wrapped__`, CX2, `ensure_live_context`, `retire_deallocations` and `live_kernel`.
    8. **The docstrings.** The fixed text W1 must appear in `install_reset_hook.__doc__` and in each wrapper's `__doc__`. Each wrapper's `__doc__` keeps numba's original docstring first, then adds one paragraph.

    RL7's test cell is extended to match.
  - **RL8:** D-216's order: P5-B4b → P5-B5 → tests T1-T5 and the five closer edits, then freeze → merge with the archived stub applied by the architect (D-205).
  - **Tests:**
    - T1's list now covers the refused `numba.cuda.close()`, then a refused `current_context().reset()`. Across both calls, `_HOOK["resets"]`, `CUDADispatcher.configure.cache_info().currsize` and the queues' `_parcels_retired` must not change. The probe allocation follows.
    - T3 adds an AST check that item (1)'s placement holds in both nested wrappers. The test name is kept.
    - New T5 `test_the_reset_wrappers_change_nothing_without_a_reader_thread` runs in a child process. It checks:
      - W1 is in all three docstrings, and the wrappers wrap numba's originals exactly once.
      - Sequence S, in two cases: no reader thread ever started, and after a 36-step set's reader thread was joined. S1 is a direct `Context.reset`: resets +1, cache 0, queues not retired. S2 is `numba.cuda.close()`: resets +1, queues retired. S3 is a new `device_alloc` that moves current_bytes by exactly 1,000,000.
      - No WARNING or higher naming the thread, and return code 0.
    - The failure-mode paragraph covers T3 and T5, and the state after P5-B4b alone.
  - **Test map row:** owners and builds updated (P5-B4b, P5-B5).
  - **Frozen-test paragraph:** the three further closers are marked approved (D-215 (1)), and OPEN-117 (a) is recorded.
  - **Pointers:** a dated pointer in v1.53 CX5 (its "is v1.80 OPEN-117" is now decided) and in v1.77 AC3 (the wrappers also refuse; AC3 and G4.4a are unchanged).
  - Header status sentence and a change-log entry.
- orchestra/contracts/gates.yaml
  - The P5a G4.2e note has new dated sentences: decisions recorded, T1's refusal readings, T3's wrapper scan, T5. It also says that T1's close step, T3's wrapper scan and T5 fail until P5-B5 is in main.
  - Header status line and change log.
  - No gate, kind, suite, gpu flag or test path changed. The gate already selects the whole file.
- Not touched: tolerances.yaml, interfaces.py, the archived diff, src/, tests/, DECISIONS.md.

## Stub diff
orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff needs no change.
- Its docstring says "(or '... and has left since', MERGE_SPEC OPEN-118)". That stays correct under (c): stuck entries are sticky, so that wording still occurs.
- Its closer sentence is still true under RL7.
- D-216 puts the docstring condition on the wrappers in `_context.py` (P5-B5), not on the stub.

## Tests
None run: I had no Bash.
- No YAML parse of gates.yaml. The note is a `>-` folded scalar, and the new lines have the same 6-space indentation.
- I checked by reading:
  - The eight RL rows are each still one line.
  - The numba-cuda 0.30.4 sources in .pixi/envs/default (`cudadrv/driver.py`, `cudadrv/devices.py`, `dispatcher.py`: `configure` is an `lru_cache`).
  - src/parcels/gpu/cuda/_ledger.py: `device_alloc` calls `ensure_live_context`, so T5's first allocation installs the hook.

## Attempts
1 of 1.

## Contract issues (for the conductor)
1. **How "alive" is read.** I followed the brief: the wrappers call `ensure_reader_threads_stopped()`. If a reader thread is alive but not stuck, a close therefore asks it to leave and waits up to 120 s, then closes if it left.
   - That wait is the check's own behaviour, so it is arguably more than "nothing except refusing". RL7 (4) states it and gives the reason.
   - The alternative was to refuse at once whenever any registered thread is alive. That would refuse a plain `numba.cuda.close()` with a live, idle set, which closes today, so it would be a bigger change.
   - The human may want to confirm this reading.
2. **Design hazard for P5-B5.** The check must sit before and outside each wrapper's `try` / `finally`. Inside the `Device.reset` wrapper's `try`, a refusal would still retire the live context's deallocation queues in the `finally`, which is AC3's leak. Inside numba's `Device.reset`, the context would be destroyed anyway. RL7 (1), (2) and (5) and T3's scan pin this down.
3. **Docstring placement.** Today each wrapper's `__doc__` is set to numba's original. To meet "code docstring", RL7 (8) keeps the original first and appends W1. That is a documentation change the human asked for, not a behaviour change.
4. **T5 reads private internals:** `_context._HOOK`, numba's `CUDADispatcher.configure.cache_info()` and `_parcels_retired`. These tie it to numba-cuda 0.30.4's layout, which AC3's test G4.4a already relies on.
5. **Edits beyond the brief's named items, all dated, no rule changed:**
   - Pointers in CX5 and AC3. CX5 still said OPEN-117 was open.
   - The D-215 (1) approval note in the frozen-test paragraph.
   - RL8's build order, which D-216 changed.

## Proposed DECISIONS entry (for the conductor to record; the brief does not allow me to write DECISIONS.md)
"D-2xx 2026-12-11 P5-T1z: OPEN-117 (a) with its condition and OPEN-118 (c) written into MERGE_SPEC v1.80 (architect)."
- RL7 gains condition (1)-(8):
  - the check is the first statement, outside any try;
  - nothing else runs on a refusal;
  - exactly as before otherwise;
  - the `Device.reset` wrapper needs its own check (numba's `finally`);
  - docstring text W1.
- T1 has refusal readings, T3 has a wrapper placement scan, and new T5 checks the wrappers without a reader thread.
- RL8 records D-216's order.
- gates.yaml: G4.2e note only.
- The stub diff is unchanged.
- Open for the human (optional): confirm that "alive" includes the check's bounded join of a live, non-stuck thread (RL7 (4)).

## Cost
Not available to me at writing time (agent usage is returned to the conductor).

### P5-T1z cost
135,743 tokens, 67 tool uses, 534 s (agent usage as returned).

## P5-T1y-apply (D-205, D-221)
Stub applied to src/parcels/gpu/device/interfaces.py in the B4 merge commit; byte-identical to the file tested on p5-b4d-accept (gpu 271/271, 0000000315).
Cost: 26,802 subagent tokens, 7 tool uses, 40 s (recorded by conductor).
