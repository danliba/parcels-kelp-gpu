# P4-T4g — architect (opus, high) — fold in OPEN-69..74 (D-126)

**Goal.** The human decided OPEN-69 (a), OPEN-70 (a), OPEN-71 (a), OPEN-72 (b), OPEN-73 (a) and OPEN-74 (a) (D-126).
Write each decision into the contract exactly as its OPEN row's chosen option and "consequences" describe. Keep the
old text visible. Date every change "2026-11-29, P4-T4g, D-126".

1. **OPEN-69 (a), RR4.**
   - Write the frozen two-call protocol (36 + 72 steps = 108 steps, two execute calls) into RR4.
   - Write it into the tolerances.yaml P4.G4.2 prefetch_determinism quantity / horizon text. This is text only: no
     abs / rel / metric / gate value changes.
2. **OPEN-70 (a), the reader hook.**
   - Name the reader hook and fix its signature (the OPEN row proposes e.g.
     `read_record_host(ds, record, mesh, config, staging) -> None`). Choose the final name and parameters so that a
     monkeypatch of the module attribute on `parcels.gpu.device._device` sees the record index.
   - Write the stub into /home/danliba/parcels-gpu/src/parcels/gpu/device/interfaces.py:
     - it raises NotImplementedError;
     - add it to `_CONTRACT_NAMES` if that file has one;
     - follow the DM6 binding pattern;
     - no numba.cuda at import (CX1).
   - Add the "looked up at every read through the module attribute" rule to RT4.
   - Name the hook in RT4, RT6 and RR4.
   - If the parity / interfaces tables list the names of the device package, update them.
3. **OPEN-71 (a), RT4.** The test idea stands: the failure is planted at record 3, the run goes past step 72, and the
   message names 3. State in RT4 how record 3 is reached (RT3 bracket (1, 2)).
4. **OPEN-72 (b), RG3.** Drop the typed-IR (`inspect_types`) part from RG3's test idea, with the reason from the OPEN
   row. No test change.
5. **OPEN-73 (a), DS7 / BH7.** Write the frozen tests' convention into DS7 / BH7: module-level byte and reservation
   tables in `parcels.gpu.device._device`, read at each call. Name the tables as the frozen tests find them; read
   tests/contract/gpu/test_g44_plan.py and _g44lib.py.
6. **OPEN-74 (a), AS4 (2).** The measuring process samples: a baseline, a paced sampler thread, and one sample after
   the run.
7. Mark OPEN-69..74 "decided, human 2026-11-29 (D-126)" and add a change-log line.
8. While you are editing the stub file anyway: the `KernelInfo.py_func` docstring in
   src/parcels/gpu/cuda/interfaces.py may take the D-125 (a) reading. This is docstring only, and optional.
9. Log your work in DECISIONS (append) as D-127. In it, list the exact hook name and signature, which the
   test-engineer needs next.

**Files to read.**
- orchestra/briefs/_common.md.
- DECISIONS D-104, D-118..D-126.
- orchestra/reports/P4-T4f-architect.md.
- MERGE_SPEC:
  - OPEN-69..74 (:2671-2676);
  - RT3, RT4, RT6, RT7, RR4, RG3;
  - DS7, BH7, AS4;
  - DM1-DM6, CX1;
  - the change log.
- tolerances.yaml P4.G4.2.
- src/parcels/gpu/device/interfaces.py; src/parcels/gpu/cuda/interfaces.py.
- tests/contract/gpu/_g42lib.py, test_g42_prefetch.py, _g44lib.py, test_g44_plan.py (read only).

**Files you may write.**
- /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md;
- /home/danliba/parcels-gpu/orchestra/contracts/tolerances.yaml (P4.G4.2 prefetch_determinism text only);
- /home/danliba/parcels-gpu/src/parcels/gpu/device/interfaces.py (one new stub);
- /home/danliba/parcels-gpu/src/parcels/gpu/cuda/interfaces.py (docstring only, optional);
- /home/danliba/parcels-gpu/orchestra/DECISIONS.md (append D-127).

You may NOT write tests/ or gates.yaml.

**Contract sections.** As listed. **Dependencies.** main 1362eb84 plus the uncommitted P4-T4f draft (MERGE_SPEC,
DECISIONS D-125, D-126). Keep that draft.
**Tests that must pass.** None run. The conductor checks:
- YAML parses, and the parsed diff is text only;
- the stub imports without numba.cuda;
- the stub raises NotImplementedError;
- an AST diff of the stub file shows exactly one new name.

**Attempt budget.** One session.
**Out of scope.** Any number, tolerance value or gate. Rows other than those listed. Implementation code.

**Report.** Your final message is the report (section 8 template). Include file:line before / after for each item and
the hook's exact name and signature. Hand it back exactly once, at the end.
