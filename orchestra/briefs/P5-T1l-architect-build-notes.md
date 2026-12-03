# P5-T1l — architect (opus, high) — BUILD notes after D-180 (GB5 _face, test_g23b frozen-test change, BC4 land)

**Goal.** Text-only contract edits in orchestra/contracts/MERGE_SPEC.md (and the matching gates.yaml / tolerances.yaml
notes if they quote the changed text), each with the usual "(added/changed 2026-12-03, P5-T1l, reason D-180 …; was
"…")" marks and a change-log line; one DECISIONS entry D-181 written by you.
1. **GB5 (D-180 C, option (a)):** `_face`, the FK4 in-kernel time blend, moves into parcels.gpu.cuda._nemo with
   `_interp`, which calls it by bare global name (P5-B1 report, contract issue 1). Write this as a wording
   clarification of GB5's "the time blend stays in _step.py" (or wherever GB5 / FK4 say so). No other change of GB5's
   meaning.
2. **AC6 frozen-test change (D-180 B):** the "Frozen-test changes in Phase 5" paragraph of v1.78 says none is required.
   Add: P4a tests/contract/kelpstep/test_g23b_no_cuda_import.py::test_cx1_a_cpu_kelp_execute_never_imports_numba_cuda_and_the_c6_line_ends_with_device_cpu
   asserts the CPU C6 line ends with `device=cpu`; v1.72 AO2 appends ` output_mode=<value>` after `device=`, so the
   test is changed (logged, AC6: stub run, re-freeze, by the test-engineer, P5-T4e) to check the `device=cpu` field of
   the line, not its end. Say whether the test id changes (it must not, unless you judge the name now misleads; if a
   rename is needed, say so as a question, do not decide it).
3. **BC4 "land" reading (P5-I1 report, contract issue 3):** P5-I1 read BC4's land as nlev == 0 on element columns,
   frame row / column not counted. Do NOT decide it: check whether BC4 / BC9 / GB8 / S7 already fix it. If they do,
   say where (no edit). If they do not, raise OPEN-105 with options, your recommendation, and "pending human".

**Files to read.** MERGE_SPEC v1.25 C6, v1.68 BC2-BC9, v1.72 AO2, v1.75 GB5-GB8, v1.77 AC6, v1.78 (frozen-test
paragraph); DECISIONS D-176 .. D-180; orchestra/reports/P5-B1-numerics-engineer.md and P5-I1-integration-engineer.md
(contract issues); tests/contract/kelpstep/test_g23b_no_cuda_import.py (read only).

**Files you may write.** orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml (notes only),
orchestra/DECISIONS.md (D-181 only). No numbers, thresholds, gates, kinds, suites, test ids or interfaces change.

**Out of scope.** Any other contract change; tests; src/.
**Report.** Final message = section 8 report (what changed, by item; any OPEN raised). The conductor saves it as
orchestra/reports/P5-T1l-architect.md.
