# P4-T1e NumPy 2.5 shim note (D-110) and queued Phase 4 consistency items — architect (opus, high)
Brief: briefs/P4-T1e-architect-numpy-shim-notes.md · main checkout · Commits: none (conductor commits)
Cost: 175,639 tokens, 60 tool uses, 450 s.

## Result
PASS-WITH-ISSUES: all five items written into MERGE_SPEC.md (dated "2026-11-29, P4-T1e, <reason>", old text kept as
"was: ..."). DECISIONS D-112 appended after the conductor's D-111. gates.yaml, tolerances.yaml, interfaces.py and tests
untouched. Conductor check: git diff touches only MERGE_SPEC.md (+52/-13) and DECISIONS.md (+32, D-111 conductor and
D-112 architect). verify_manifests: only MERGE_SPEC.md mismatches, as expected before the re-freeze.

## What changed (MERGE_SPEC.md line numbers after the edits)
1. D-110 shim:
   - new row v1.47 DM7 (:2271) for src/parcels/gpu/cuda/__init__.py: imports numpy only; idempotent; comment;
     cause arrayobj.py:6859-6860, a module-level overload loaded at the first kernel compile, not at import of
     numba.cuda; D-110's report-and-stop rule; test idea for P4-T4 (gpu: false);
   - DM6 (:2270): a one-file exception;
   - math-mode paragraph (:2552-2555): environment note, no numerics change.
2. OPEN-67 (a):
   - O7 (2) (:1891): `kelp_device` at the end of the list (OUTPUT_METADATA_KEYS 10 -> 11); the frozen G3.2a / O11
     test change is a P4-T4 test change;
   - C6 (:1401) and OPEN-50 (:2230): pointers;
   - new v1.57 OPEN-67 row (:2568), decided (a) (D-108);
   - status lines (:58-61).
3. D-106 (4):
   - B3 (:1231): 175.7 MB with T+S (175,727,760 B);
   - B4 (:1232): 702.9 MB (702,911,040 B);
   - CK11 test idea (:1759): `device=`;
   - M4 test idea (:1198): LLVM IR via inspect_llvm (FK11 (2)).
4. D-107 (5) (clarification): OPEN-49 (b) (:2229), OPEN-60 (:2240) and the v1.51 intro (:2380) now say 10 GB RAM +
   8 GiB swap.
5. D-109 (clarification): OPEN-60 resolution (:2240) and N9 (:2673): N9-1 closed as a measurement artifact.
Change log :372-389.

## Tests
None run (no Bash). No tolerance, gate, suite, test path, signature or contract-name-list change, apart from O7 (2)
gaining `kelp_device` (human).

## Contract issues
1. OUTPUT_METADATA_KEYS also lives in the stub src/parcels/kelp/io/interfaces.py:243-246 (docstring :262-268), in
   _io.py:50-53 (assert at :223; integration BUILD) and in tests/contract/output/_out.py:44-45. test_g32a_schema.py:212
   asserts stub == test copy, so the stub and the test must change in the same pass. Owner and slot: conductor
   question.
2. Open question, not written: a process that compiles a CUDA kernel before importing parcels.gpu.cuda still fails
   (GPU-test scratch kernels FK9/FK11, HD3, AS4, smoke scripts). D-110 does not say whether the gpu conftest (or each
   such test) must import parcels.gpu.cuda first.
3. There is no gate home for the DM7 test in the v1.66 gate map / gates.yaml. Likely P4a G2.3b
   (test_g23b_no_cuda_import.py). That is a P4-T4 gate-map change.
4. The gates.yaml kelpstep note still says 3.3 GB (measured 8.16 GB). Assigned to P4-T1e2 (D-111).
5. Fact: importing parcels.gpu.cuda.interfaces in CPU-only test processes now runs the shim. No numerical effect.

## Out of scope, noticed
- v1.61 BR6 (:2632) still says "D-102: swap 3 GiB until the human's WSL restart".
- v1.56 status cells for N9-1 and PHASE-P3 8 (:2496, :2499) do not record D-109's closure.
- N9 (:2673) and the v1.66 BUILD split (:2775) name orchestra/perf/P4-P0-n91-profile.md, which does not exist. The real
  report is orchestra/reports/P4-P0-perf-runner.md.
