# P5-T1x — architect (opus, high) — write D-209: OPEN-116 (b), (P1)-(P4), old-checkpoint rule

**Goal.** Turn the human's approvals (D-209) into contract text, dated notes with "was" kept (main checkout, no commit):
1. OPEN-116 decided (b): status line in the row; dated notes on v1.47 HD4's `h2d:lifetime` parenthesis and on BL5's
   "counted in PrefetchStats as `h2d:lifetime` (HD4)" clause: slot_state bytes only (== retired count), the launch list
   uploaded at HD2 (vii) counted under `h2d:launch_list`. Your proposed test idea (a second, never-retiring cohort so
   the list is non-empty at (vii)) recorded as a test idea only.
2. (P1)-(P4) approved as written in your P5-T1w block: (P1) v1.25 C3 defaults list gains `lifetime_s` = none (off);
   amend the archived stub diff orchestra/archive/P5-T1v-stub-lifetime_s.diff so the `resolve_run_config` /
   `load_run_config` docstrings list it too (write a NEW file orchestra/archive/P5-T1x-stub-lifetime_s.diff — the full
   stub diff incl. the docstring lines — and reference it from D-205's notes; keep the old file). (P2) PW9 "Rules"
   pointer to PW3's D-203 / D-206 notes. (P3) v1.79 BL7 / v1.34 CK7: checkpoint format stays version 1 (CK9
   precedent). (P4) BL5 / BL6: on the GPU path with Python user kernels retirements ride `h2d:user_kernel`, no
   `h2d:lifetime` entry.
3. (P3) addition from the human: BL7 / CK7 state "a checkpoint written by a build without the built-in lifetime (meta
   config without `lifetime_s`) loads with lifetime_s = None and its continuation is bit-identical to that build's
   continuation (CK13 (1)-(4))"; test idea: F-G's gate-P4 checkpoint ~/data/golden/p5/gpu_ref/restart_i/i1_ckpt.npz
   resumed on the GPU build equals F-G's own continuation bitwise and reports lifetime_s None (P5b.G4.2d, new tolerance
   row `P5b.G4.2d legacy_checkpoint`, abs 0, rel 0, metric "bitwise per particle_id, as P5a.G4.2b"); and a CPU variant
   (P5b.G3.1b `legacy_checkpoint`) only if a pre-lifetime CPU checkpoint exists in golden (grep tests/golden/MANIFEST.sha256
   for ckpt; say what you found). Add the tolerance row(s) to tolerances.yaml (P5b block) — this is the approved test the
   human asked for; values abs 0 / rel 0 only; no gate change (the gates select whole files).
4. Move the status of (P1)-(P4) and OPEN-116 to "approved 2026-12-11 (D-209)".
**Files to read.** DECISIONS D-205, D-208, D-209; orchestra/reports/P5-T1w-architect.md; MERGE_SPEC rows named; the
P5a.G4.2b tolerance row and test tests/contract/stream/test_g42b_reference_identity.py (read only: how restart case
(i) uses i1_ckpt.npz); tolerances.yaml P5b block.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml (comments only);
orchestra/archive/P5-T1x-stub-lifetime_s.diff (new).
**Attempt budget.** 1 pass. **Out of scope.** tests, src, decisions not in D-209.
**Report.** Final message = section 8 report. Saved as orchestra/reports/P5-T1x-architect.md.
