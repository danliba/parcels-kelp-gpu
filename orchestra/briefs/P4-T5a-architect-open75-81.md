# P4-T5a — architect — fold OPEN-75..OPEN-81 into the contract (D-142)

**Goal.** The human approved OPEN-75..81 as recommended (D-142; details D-133, D-134, D-136, D-137, D-140). Write the
contract side only. Keep the old text visible; date every change "2026-11-30, P4-T5a, D-142". Text changes only: no
abs / rel / metric / gate value changes.
1. **OPEN-81 (a), CONTRACT CHANGE, v1.60 GS1** (orchestra/contracts/MERGE_SPEC.md:2756): the user lifetime kernel deletes
   only EVEN-numbered particle ids at age >= 43200 s (odd ids live the whole day), so the run lasts 72 steps and RETIRED
   slots and the HD2 (iv) per-step sync still occur. Update the GS1 test idea if it names counts that change. Grep
   MERGE_SPEC, tolerances.yaml and gates.yaml for other GS1 / 43200 / "72 timed" text (LT1, TM3, AS5, B6 ...) and keep
   them consistent; list every place you touched.
2. **OPEN-75 (a), v1.48 FK11** (:2435): clarify that on numba-cuda 0.30.4 `fastmath=True` leaves no fast-math flags in
   the LLVM IR of float64 arithmetic (it reaches only the NVVM options and float32 libdevice substitutions), so the
   FK11 (4) self-test plants a kernel whose fastmath is visible to the scan (float32 math.cos -> fast libdevice call) or
   the scan reads the planted kernel's NVVM options / PTX. Say what the FK11 (2) IR scan can and cannot detect.
3. **OPEN-79 (b), tolerances.yaml P4.G4.3 time_blend** (:1769-1771) and v1.65 F-C (:2862) if it describes the blend
   fixture: the test takes the START state from p2/kelp_step/start_h000.npz (from which F-C was made); F-C
   blend/start_h000_a037.npz supplies alpha, dt, dt_to_next and the start-position u, v, w; its lon / lat / z / elem are
   after-step values.
4. OPEN-76, -77, -78, -80 need no contract text (test or harness defects; W9 stands as written). Mention that in the log.
5. Add rows OPEN-75..OPEN-81 to the OPEN table, each "decided, human 2026-11-30 (D-142)" with a one-line summary, and a
   change-log line.
6. Log your work in DECISIONS (append) as D-143: every changed place (file:line) and the exact new GS1 wording, which the
   test-engineer needs next.
**Files to read.** orchestra/briefs/_common.md; DECISIONS D-133..D-142; the MERGE_SPEC / tolerances rows above (grep,
do not read the whole file); tests/contract/gpu/_gs1_child.py (read only) for how GS1 is built.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/tolerances.yaml,
orchestra/contracts/gates.yaml (only if GS1 text is there), orchestra/DECISIONS.md (append D-143).
**Out of scope.** tests/, src/, the freeze (test-engineer re-freezes after you).
**Report.** Final message: every change (file:line, before / after), the D-143 text. Hand it back exactly once.
