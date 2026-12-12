# P5-T4p — test-engineer — G4.3 scan name resolution, G3.1b warning equality, T5 byte-exact (D-219)
**Goal.** Three frozen-test fixes, no tolerance or assertion loosened:
1. tests/contract/gpu/_g43lib.py `module_file()` / `package_closure()`: when a from-import name is not a module
   (find_spec raises ModuleNotFoundError or returns None), skip it ONLY if the parent module imports fine and the name
   resolves to an attribute of it (class, function, constant), e.g. `from parcels.gpu.interfaces import WSource`. A name
   that resolves to nothing (parent fails to import, or attribute missing) must still fail the scan loudly. Add a small
   self-test in the G4.3 file showing both cases (real attribute skipped; bogus name fails).
2. tests/contract/runloop/_bl.py `run_plan` (and the G3.1b test where needed): record the warnings raised during the
   built-in run and the reference run (category + message text, in order) instead of letting the pyproject
   filterwarnings=error abort the run, and assert the two lists are equal. Every other check unchanged. The stock
   ParticleSetWarning from _warn_outputdt_release_desync is the known case (STATUS Q2).
3. tests/contract/gpu/test_g42e_reader_lifetime.py T5: compare the W1 docstring text byte-exactly (today it normalises
   whitespace); if the byte-exact form differs from MERGE_SPEC RL7 W1 as written, report it, do not edit the contract.
**Then** freeze-ids for the touched suites (gpu, runloop), `verify_manifests.py freeze`, `... check`. Do not run heavy
suites; collect-only and the single new self-test are fine.
**Files to read.** MERGE_SPEC v1.80 RL7 + G3.1b / BL rows; DECISIONS D-216, D-219; STATUS parked Q1/Q2 text;
orchestra/reports/P5-B5-numerics-engineer.md, P5-B6-integration-engineer.md; the three files above;
tests/contract/gpu/test_g43_source_scan.py; tests/contract/runloop/test_g31b_builtin_lifetime.py; pyproject.toml
(filterwarnings, read only).
**Files you may write.** tests/contract/gpu/_g43lib.py, test_g43_source_scan.py, test_g42e_reader_lifetime.py;
tests/contract/runloop/_bl.py, test_g31b_builtin_lifetime.py; tests/MANIFEST, expected_ids.
**Contract sections.** RL7 (W1), G4.3 (FK11.3, FK8, SU2), G3.1b, BL1-BL11.
**Tests that must pass.** Collect-only gpu and runloop; the new scan self-test; on main the G4.3 scan still passes.
(The conductor runs the full gpu suite on the reader-fix candidate and runloop on the BL candidate.)
**Attempt budget.** 3 attempts per item. **Dependencies.** 53215140 (G4.2e tests) in main.
**Out of scope.** src/, contracts, tolerances, pyproject.toml. Main checkout; do not commit (conductor commits). One
plain command per Bash call (no pipes, &&, ;); Write / Edit only; Python via orchestra/bin/run. No git reset/stash.
**Report.** orchestra/reports/P5-T4p-test-engineer.md (section 8), incl. the exact diff of each item.
