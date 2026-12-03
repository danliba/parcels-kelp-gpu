# P5-T1i — architect — pre-freeze clarifications and the D-170 / D-171 additions

**Status: READY (2026-12-03).**
- Main checkout; committed contract 8f955426. Do not commit.
- Mark each change "2026-12-03, P5-T1i, reason D-17x" (the decision that asks for it) and keep the old text as "was".
- A test-engineer (P5-T4b) works in tests/contract/stream/ in parallel (rows AO, SK, BC4 / BC9 / BC11, FW6, AC5). Keep
  edits to those rows to what this brief asks.

**Goal.** These are clarifications: no number, threshold, gate, kind, suite, gpu flag or test id changes. Where a
clarification needs a choice beyond what the named decision or an existing convention gives, write it as an OPEN
(next free number) with options and a recommendation, marked pending human. Do not decide it.

1. **D-173 (3): P5-T1h carried items** (orchestra/reports/P5-T1h-architect.md, "Out of scope, noticed" 1, 3, 4, 5):
   - who records which BC8 precondition held (P5a.G4.2b, or the P4 G4.1 fallback) and where (suggested: the
     perf-runner, in G5.6, next to the gates-run line);
   - BC8's probe figures when the early baseline stands (P5-P0's own probes vs the re-check's B medians), and P5-P0's
     probe repeat count;
   - the day-30 kelp_state dump (BC10) for the extra warm 2M partner month (DW2 (ii));
   - one head commit for the re-check, G5.9 and the cold-read pair in P5-P1, with no merge in between.
2. **D-170: WF3.** Extend WF3 from G4.6 to G5.6: Wyatt Sieminski's fork at bc714add, in the WF3 environment, on case 2
   layout (a) at 1M and 2M, GPU only.
   - Report only; never part of BC8, BC13 or any acceptance rule.
   - 2M only if the 1M VRAM peak (max_memory_reserved) is ≤ 4.5 GB.
   - R-010 / R-011 notes; a separate section of P5-G5.6-bench-case2.md.
   - Public label "WY GPU (comparison)" (D-172).
   - v1.78 BUILD split: P5-W1 (integration-engineer, bench/ only: run_wyatt_gpu reads the BC5 layout (a) file and the
     case 2 settings; after P5-I1, off the critical path) and P5-P0b (perf-runner, after P5-P0, only while no gated
     task waits on the machine lock).
3. **D-171: the float64 share in G5.9.** PW1 and tolerances.yaml P5.G5.9 report contents gain: the share of per-step
   time spent in 64-bit arithmetic (input for a later fast mode). If PW1 does not already fix how it is measured (Nsight
   Compute counters may be unavailable under WSL2), propose the method with a fallback as an OPEN.
4. **D-173 (3): test-engineer questions.** Answer each in its row, following the reading the test already uses where
   it is consistent with the contract:
   - (a) GB2: the string that selects the backend. resolve_grid_backend(layout: str) says "the value detect_layout
     reports", but detect_layout returns a KelpLayout dataclass. The test passes "nemo". Fix the stub docstring
     (src/parcels/gpu/backend/interfaces.py, docstring only) and GB2 together.
   - (b) AC12: which item the message names when a file's size and sha256 both differ. The test expects "size".
   - (c) AC3: the observable "pending deallocation count". The test uses
     `len(current_context().memory_manager.deallocations)`.
   - (d) AC1: how compile_scan_twin is shown to carry the production dispatcher's options. The test flips the real
     dispatcher's targetoptions["fastmath"] and requires every non-device cuda.jit / compile_ptx call made during the
     twin compile to carry it.
   - (e) AC7: if P5-I1 pins AO3's output staging buffers in parcels.gpu.stream._stream, is that on the allow-list?
     Today the allow-list is the reader's two pinned buffers in parcels.gpu.device._device.
   - (f) RW1 / RT3: whether depth 3 (and depth 4) is expected to load the optional lookahead record. The tests allow
     it at either depth.
   Details: orchestra/reports/P5-T4a-test-engineer.md and P5-T4c-test-engineer.md, "Contract issues".
5. **Bookkeeping.** Change-log entries in every file touched; one DECISIONS entry, D-174, listing the rows changed
   and any OPENs raised (pending human).

**Files to read.** DECISIONS D-167 .. D-173; orchestra/reports/P5-T1h-architect.md, P5-T4a-test-engineer.md,
P5-T4c-test-engineer.md. MERGE_SPEC rows: WF3 (~2822), v1.68 BC8 / BC10 / BC12 / BC13, v1.70 RW1 (~3357), v1.71
DW2, v1.75 GB2 (~3473), v1.76 PW1 (~3496), v1.77 AC1 / AC3 / AC7 / AC12 (~3522-3533), v1.78 BUILD split.
tolerances.yaml P5.G5.6, P5.G5.9; gates.yaml G5.6, G5.9; src/parcels/gpu/backend/interfaces.py.

**Files you may write.**
- orchestra/contracts/MERGE_SPEC.md.
- tolerances.yaml and gates.yaml: text and change logs only.
- src/parcels/gpu/backend/interfaces.py: docstring only.
- orchestra/DECISIONS.md: D-174 only.

**Contract sections.** As above.
**Tests that must pass.** None run; YAML and the stub must parse (the conductor checks).
**Attempt budget.** One session.
**Dependencies.** 8f955426; D-170 .. D-173.
**Out of scope.** Numbers, thresholds, test ids, gate kinds, suites; tests/; anything else (list it under "out of
scope, noticed").
**Report.** Final message: rows changed per goal item (one line each); OPENs raised, with recommendations; out of
scope, noticed. The conductor saves it as orchestra/reports/P5-T1i-architect.md.
