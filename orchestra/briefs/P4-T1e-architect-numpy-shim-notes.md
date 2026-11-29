# P4-T1e — architect (opus, high) — NumPy 2.5 shim note (D-110) + queued Phase 4 consistency items

**Goal.** Write human-decided and fully determined items into the contract. There is no new design question: if an item
is not fully determined by the cited decision, do not write it; report it as an open question. Date every amendment
"2026-11-29, P4-T1e, <reason>", keeping the old text visible ("was: ...").

1. **D-110: NumPy 2.5 compatibility shim** (human decision).
   - New row (e.g. v1.67 or a DM row, your choice of place, MERGE_SPEC Phase 4 rows) for
     `src/parcels/gpu/cuda/__init__.py`. Before numba.cuda is imported anywhere in the package, it does
     `if not hasattr(numpy, "row_stack"): numpy.row_stack = numpy.vstack`.
   - The file imports numpy only. It never imports numba / numba.cuda or any submodule, and creates no context (so CX1
     and CX2 hold).
   - It carries a comment: "to be removed when numba-cuda supports NumPy 2.5". Cause: numba-cuda 0.30.4
     arrayobj.py:6860 calls np.row_stack, which NumPy 2.5.4 removed. NumPy stays 2.5.4, with no environment change.
   - Idempotent. It does nothing when numpy has row_stack.
   - Test idea, to be written by the test-engineer in P4-T4 (gpu: false part): in a fresh subprocess with
     `numpy.row_stack` deleted first, `import parcels.gpu.cuda` sets it to numpy.vstack, and "numba.cuda" is not in
     sys.modules afterwards.
   - Amend v1.47 DM6's sentence "`__init__.py` optional, empty or importing only `.interfaces`" with this one
     exception, for parcels/gpu/cuda/__init__.py only.
   - Add one line to the GPU math-mode / environment notes, if there is a natural place: the shim aliases a removed
     NumPy name; it changes no numerics.
2. **OPEN-67 = (a)** (human, D-108 (1)). The device metadata key is `kelp_device`, added at the END of v1.39 O7 (2)'s
   list.
   - Write it into O7 and wherever OPEN-50 (a) / C6 point to "the key".
   - Mark OPEN-67 decided (a), human 2026-11-29 (D-108).
   - The frozen G3.2a / O11 schema test change (OUTPUT_METADATA_KEYS grows by `kelp_device`) is logged as a P4-T4
     test change. State that in the row; do not edit tests.
3. **D-106 (4), queued consistency fixes** (fully determined by approved rows):
   - B3/B4 T+S figures per v1.50 RT1 / v1.62 BH6;
   - CK11's INFO line gains `device=` (v1.54 RD2);
   - v1.17 M4's check reads the LLVM IR (OPEN-52 (a), FK11 (2)).
4. **D-107 (5), clarification (D-054)**: the narrative "11 GiB + 3 GiB swap (D-098 (1))" in OPEN-49 (b), OPEN-60 and
   the AS intro becomes "10 GB RAM + 8 GiB swap (D-107)". No number in any check changes.
5. **D-109, clarification**: in N9 and OPEN-60, record that P4-P0 closed N9-1 as a measurement artifact.
   - Cold kelpstep peak: a19d7c4a 8049.3 MB vs 08e5e565 8160.5 MB, +1.38 % < 5 %. The old 6844 MB came from an
     uncommitted working copy.
   - Report: orchestra/reports/P4-P0-perf-runner.md.
   - Also: gates.yaml suites.kelpstep's note still says "About 3.3 GB peak" with `peak_rss_gb: 3.3`. Do NOT change
     the number (MP1 decides by measured peak; any number change is a human question). Just report it under
     "Contract issues" with the measured 8.16 GB.

Change-log line in MERGE_SPEC "P4-T1e, reason D-110, D-108 (1), D-106 (4), D-107 (5), D-109". Append a DECISIONS entry
for the clarifications only if your usual practice requires it; D-110 itself is already recorded.

**Files to read.** orchestra/DECISIONS.md D-104, D-106 .. D-110; orchestra/reports/P4-T1c2-architect.md;
orchestra/reports/P4-P0-perf-runner.md; MERGE_SPEC.md v1.39 O7, v1.25 C6, v1.17 M4, v1.19 B3/B4, v1.34 CK11,
v1.46 OPEN-49/50/52/60/67, v1.47 DM1/DM6, v1.50 RT1, v1.53 CX1/CX2, v1.54 RD2, v1.62 BH6, v1.63 N9, AS intro (~line 2357);
gates.yaml suites block (kelpstep).

**Files you may write.** /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md;
/home/danliba/parcels-gpu/orchestra/DECISIONS.md (append only). Not gates.yaml, tolerances.yaml, or any interfaces.py
(no stub changes: the shim is not a contract name).

**Contract sections.** As listed. **Tests that must pass.** None run (no Bash). No tolerance, gate, test path,
signature or name-list change, apart from O7 (2)'s list gaining `kelp_device` (human-decided).
**Attempt budget.** One session. **Dependencies.** 7dbd6596 (main). **Out of scope.** Anything else; report under
"Out of scope, noticed".

**Report.** Final message (section 8 template): each item with file:line and before/after text; conductor saves
orchestra/reports/P4-T1e-architect.md.
