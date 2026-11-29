# P4-T4f — architect (opus, high) — gpu contract notes from P4-T4d / P4-T4e

**Goal.** Resolve the 12 gpu contract notes that the test-engineers raised while writing the frozen gpu suite. They are
queued by D-123 (4) and D-124 (3). For each note, decide which of two classes it is in. Each class has a fixed action.

**(A) Clarification (D-054).**
- Test: it is a pure clarification. It changes no number, tolerance, gate or expected test outcome, and it adds no new
  contract name (no stub change). It follows KELP or an existing convention.
- Action: write it into MERGE_SPEC.
  - Date it "2026-11-29, P4-T4f, clarification (D-054), D-123 / D-124".
  - Keep the old text visible.
  - Log it in DECISIONS (append) as one entry D-125 with lettered items.
- If the frozen test already does what the clarification says, state that.
- If the frozen test would have to change, it is NOT class (A).

**(B) Contract change, for the human.**
- Test: anything else. Examples: a new hook or contract name, a changed test idea, an expected outcome that differs
  from what the frozen test asserts.
- Action: do NOT write it into the contract. Add it as OPEN-69, OPEN-70, ... to MERGE_SPEC's OPEN table, in the
  existing format: question, options, recommendation, consequences, status "open".
- In each OPEN, say which frozen test (file::test) would change under each option.

The notes. The test-engineers' wording and evidence are in the two reports below.

From P4-T4d (orchestra/reports/P4-T4d-test-engineer.md, "Contract issues"):
1. RR4: a 72-step run from t = 0 never changes bracket, so "delayed run late_count > 0" cannot hold. The test uses a
   two-call protocol (36 + 72 steps).
2. RT4 / RT6 "reader monkeypatched": no hook is named. The test patches xarray
   `ImplicitToExplicitIndexingAdapter.get_duck_array` on the prefetch thread.
3. RT4 reader exception: the record number 3 is not observable from the patch point. The test checks only "raises,
   message contains 'record'".
4. FK11 (2): `KernelInfo.py_func` is the Python function or the production dispatcher? The test accepts either.
5. FK11 (3): float atomics are recognised only by array-name tokens.
6. RG3: the typed-IR (`inspect_types`) part is untested; only the PTX part is.
   - Decide whether the test idea stands as written (then it is a test gap: say so, and it goes to the human with the
     rest), or whether it is clarified.
7. (note only) The restart cases need ~10 child processes at the default 2.5 M checkpoint capacity. Say whether the
   contract asks anything here. Usually not: then note it and do nothing.

From P4-T4e (orchestra/reports/P4-T4e-test-engineer.md, "Contract questions"):
8. DS7 / BH7: no hook for the "extra 100 B column" / "biology reservation" plan monkeypatch. The test patches a
   module-level dict or a `*BIOLOGY*` int constant in `parcels.gpu.device._device`.
9. CS1 with dt < 0: are release times `-k * 86400` with dt = -1200 the same capacity (375)?
10. AS3 INFO line: the test requires the substrings capacity=, source=, depth=, total=, budget=, per_slot=.
11. LT1 kernel names: the test requires >= 2 kernels besides `_kelp_step_kernel` and one name containing "gather" or
    "scatter".
12. AS4 (2) "per step boundary" peak: the child samples with a thread. Is an accessor wanted? Also, on WSL the
    device_wide check asserts only that samples exist.

For each of notes 1-12, read the frozen test that implements it, so you know what the test actually asserts. Use the
file names in the two reports.

**Files to read.**
- orchestra/briefs/_common.md.
- DECISIONS D-048, D-054, D-104, D-118..D-124.
- The two reports above.
- MERGE_SPEC rows:
  - RR4, RT4, RT6, RT7;
  - FK11, RG3, RG7;
  - DS1, DS6, DS7;
  - AS1-AS6, GS1, GS2, CS1-CS3;
  - BH6, BH7;
  - LT1-LT3, TM1-TM3, SU1-SU3;
  - CK9 / CK11 (for 7);
  - v1.66.
- tolerances.yaml P4.G4.2, P4.G4.4, P4.G4.5.
- tests/contract/gpu/ (read only).

**Files you may write.**
- /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md (class (A) text, OPEN rows, change-log line);
- /home/danliba/parcels-gpu/orchestra/DECISIONS.md (append only: D-125).

You may NOT write:
- tests/;
- src/ stubs;
- gates.yaml or tolerances.yaml (a needed change there is class (B)).

**Contract sections.** The rows listed above; the OPEN table; the change log.
**Tests that must pass.** None are run. The tests stay frozen; the conductor re-freezes only the MERGE_SPEC hash.
**Attempt budget.** One session. **Dependencies.** main be7ad1e5 (final gpu freeze, D-124).
**Out of scope.** Every other row; any number, tolerance or gate.

**Report.** Your final message is the report (section 8 template). Include:
- a table with one line per note: note, class (A or B), MERGE_SPEC location (file:line), D-125 item or OPEN id;
- for class (B), your recommendation;
- for each class (A) item, a confirmation that its frozen test needs no change.

Hand back exactly once, at the end.
