# P3-B2a — integration-engineer — slots, releases, output, run-setup rows (no checkpoint yet)

Goal: implement, per MERGE_SPEC v1.44's BUILD split for P3-B2a:
- src/parcels/kelp/io/_io.py with all 15 names of src/parcels/kelp/io/interfaces.py (bound by its
  `_bind_implementation`); write_checkpoint / read_checkpoint / resume_from_checkpoint may raise NotImplementedError
  (P3-B2b).
- src/parcels/kelp/run/_run.py: K3 (5a) R30 (`check_step_grid`), K3 (8) SL5 (`resolve_capacity`, capacity refusal),
  K5 (0) release write / queue / lazy sweep (SL1-SL4, SL11, `free_retired`), SL12 user codes, the record-build
  accessor (AU4, `kelp_record_builds`), AU6 (W file record times one by one), AU7; AU8 in the T/S/W reader path.
- Front end: src/parcels/_core/particleset.py (SL6 `add` before/after the first execute, O6, O12) and
  src/parcels/_core/particlefile.py (O2 (2), O3, O7 (2), O9 (2): kelp_status / failure_reason columns, metadata incl.
  parcels_fork_commit, row rules); the stock Parcels path must stay unchanged (G2.3 user script and stock schema).
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.32-v1.44 (:1457-1880) with focus v1.33, v1.35 R30,
v1.36, v1.39, v1.41 AU4, AU6-AU8, v1.42; v1.24 K3/K5 (grep "| K3 |", "| K5 |"), v1.14 I1-I4; tolerances.yaml P3.G3.1,
P3.G3.2a, P3a; src/parcels/kelp/io/interfaces.py, src/parcels/kelp/run/interfaces.py, _run.py,
src/parcels/kelp/_conversion.py (read_tsw), src/parcels/_core/particleset.py, particlefile.py, kernel.py;
tests (read only): tests/contract/runloop/test_g31_*.py, tests/contract/output/test_g32a_*.py,
tests/contract/conversion/test_g11b_tsw_frame.py, tests/contract/kelpstep/test_g21a_forcing_setup.py,
test_g23a_kernel_plugin.py; stock reference E/parcels/_core/particlefile.py (read only).
Files you may write: src/parcels/kelp/io/_io.py (new), src/parcels/kelp/io/__init__.py (if needed, keep the stub
binding), src/parcels/kelp/run/_run.py, src/parcels/kelp/_conversion.py (AU8 only), src/parcels/_core/particleset.py,
src/parcels/_core/particlefile.py, src/parcels/_core/kernel.py (only if K5 needs it). NOT interfaces.py, not
src/parcels/gpu/** (P3-B1 in parallel), not tests.
Contract sections: v1.33 SL1-SL12, v1.35 R30, v1.36, v1.39 O1-O14, v1.41 AU2, AU4, AU6-AU8, v1.42.
Tests that must pass: runloop G3.1 files (test_g31_*), output G3.2a files (test_g32a_*), conversion test_g11b_tsw_frame,
kelpstep test_g21a_forcing_setup, test_g23a_kernel_plugin, and no regression in kelpstep/conversion/wfield
(G2.1 bit-identity). Run only via `orchestra/bin/run python tests/check.py suite <name> --task P3-B2a --budget 5 [-k
expr]` (heavy suites take the exclusive machine lock; P3-B1 runs in parallel: wait, never bypass; WSL RAM 7.9 GB).
Attempt budget: 5 runs per failure signature.
Dependencies: step 3 commit (frozen P3 tests).
Out of scope: checkpoint/restart CK1-CK13 (P3-B2b), R31 in the step (P3-B1), G3.2b end to end (P3-B3 if needed);
contract changes (stop and report).
Report: final message, ORCHESTRA section 8 task report template. Commit on your worktree branch; no Co-Authored-By
trailers (CLAUDE.md). Literal absolute paths.
