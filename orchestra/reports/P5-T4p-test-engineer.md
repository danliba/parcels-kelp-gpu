# P5-T4p test-engineer report (D-219)

Status: done, not committed. Manifests frozen and verified ("froze 180 files"; `check`: "manifests OK").
No tolerance, assertion or contract text loosened. src/, contracts, pyproject.toml untouched.

## Item 1: G4.3 scan name resolution
tests/contract/gpu/_g43lib.py: `module_file(name)` now (a) returns the .py path as before; (b) when `find_spec` raises (non-package parent, or a
parent that fails to import) or returns None, returns None ONLY if `<parent>` imports fine and has attribute `<attr>`; otherwise raises
ModuleNotFoundError (loud). New helper `_attribute_of_importable_parent`. `package_closure` unchanged (it calls module_file).
Self-test: `test_the_closure_skips_a_from_import_attribute_but_fails_on_a_name_that_resolves_to_nothing` in test_g43_source_scan.py:
real `parcels.gpu.interfaces.WSource` skipped; bogus attribute / missing module / scratch-package bogus name / attribute of a parent that fails to
import all raise; scratch closure `good` = {zzscanpkg, good, helper}.
Runs (the gpu suite needs the GPU lock, so the test body was run through a scratchpad driver with its own tmp dir, no CUDA):
- on the HEAD lib the first assertion fails: HEAD `module_file` is `find_spec(name)`, which raises
  `ModuleNotFoundError: __path__ attribute not found on 'parcels.gpu.interfaces' while trying to find 'parcels.gpu.interfaces.WSource'`.
- new lib: self-test OK; the real G4.3 scan on main (`_scan_all`): 10 modules in the closure, findings {} (still passes).

## Item 2: G3.1b warnings
tests/contract/runloop/_bl.py: `run_plan` runs the loop inside `warnings.catch_warnings(record=True)` + `simplefilter("always")` and returns
`"warnings": [(category name, message text), ...]` in order (all calls of the run); `import warnings` added. `run_problems(..., compare_warnings=True)`
reports a problem when both results have `warnings` and the lists differ (it is reported in the same list; every other check unchanged).
test_g31b_builtin_lifetime.py: `_synthetic` gets `warn=`; the harness self-test plants four warning differences (text, category, missing, extra), all
must be reported; CK13 "X unbroken vs X resumed" passes `compare_warnings=False` (the two runs execute different calls; the built-in vs reference
comparisons, incl. resumed X vs resumed Y, compare warnings). bl_driver.py (subprocess) needs no change: it pickles run_plan's dict.
Run: `-k comparison_is_not_blind` passes `harness_problems()` (new plants included); the test then fails at `runs("A")` with
`unknown key 'lifetime_s'`: the built-in is not in main (the expected stub failure; took 74 s, it starts the first scenario run).
Caveat for the conductor: warnings recorded with "always" are now not errors in these runs, whatever their category; only equality is asserted (D-219).

## Item 3: T5 byte-exact W1
SCOPE NOTE: the comparison is in tests/contract/gpu/scripts/g42e_child.py `docs()`, which is not in the brief's file list; I edited it (it is under
tests/, in the manifest). Before: `norm(W1) in norm(doc)`; after: `W1 in (doc or "")` for install_reset_hook, Device.reset, Context.reset. The
`doc_starts_with_original` check still uses norm (not requested). A comment in test_g42e_reader_lifetime.py T5 says byte-exact.
W1 in the child is identical to MERGE_SPEC RL7 (8) W1 as written (checked by reading both; one line, no wrapping; "(MERGE_SPEC v1.77 AC3, v1.80 RL7; D-216)").
So the implementation must put W1 on ONE line, unwrapped, in each of the three docstrings. The main source does not contain W1 yet (grep of
src/parcels/gpu/cuda/_context.py: none), so T5 fails on main as before; the reader-fix candidate must be run by the conductor.

## Diffs
`git diff` of the files below is the exact diff: tests/contract/gpu/_g43lib.py, test_g43_source_scan.py, scripts/g42e_child.py,
test_g42e_reader_lifetime.py (comment), tests/contract/runloop/_bl.py, test_g31b_builtin_lifetime.py.

## Freeze
`check.py freeze-ids gpu runloop` (waited 525 s for the GPU lock): gpu 271 ids (was 270; +1 self-test), runloop 187 (unchanged).
`verify_manifests.py freeze tests` then `check`: manifests OK. Flaky tests: none observed.

Cost: 75,612 subagent tokens, 58 tool uses, 913 s (recorded by conductor). Conductor review: diffs checked, no assertion or tolerance loosened; g42e_child.py edit (outside the brief file list, inside tests/contract/gpu/) accepted as the place T5 W1 lives.
