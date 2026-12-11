# P5-T4m — test-engineer (sonnet, medium) — fix: frozen G4.2d file destroys the stream suite's CUDA context (D-210)

**Problem.** Full `stream --gpu` on main e5da1ba9: 82/183 passed (results stream/0000000237; log
/home/danliba/bench-runs/ctl-e5da1ba9-stream.log). Apart from the 10 expected G4.2d failures (unknown key lifetime_s),
91 tests from test_g43a onward (g43a, g51 ring / time_interp / trajectory_wrap, g53 async / writer_error /
stock_readable setup, every G5.7 setup) fail with CudaAPIError CUDA_ERROR_CONTEXT_IS_DESTROYED (cuMemGetInfo in
cuda.current_context()); the log also shows cuDevicePrimaryCtxRelease -> CUDA_ERROR_INVALID_CONTEXT. Before the P5b
file the suite passed 173/173 (gates P5 at 14635059, stream/0000000222). The P5b file runs children through
_bllib.run_python_child, which calls S.release_parent_context() first (CX5 / GS2).
**Goal.** Make tests/contract/stream/test_g42d_builtin_lifetime_gpu.py (and its helpers) leave the session in the state
the rest of the suite expects, without changing what any test asserts. Diagnose first, then fix:
1. Reproduce cheaply: `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite stream --gpu --task P5-T4m -k "g42d or g43a"`
   (and, if needed, `-k "g42b or g42d or g43a"`). Compare with how the suite's existing child-process tests
   (S.run_child users, _streamlib.release_parent_context, conftest CX5 fixture) close and re-create the context; find
   which object (cached device arrays / dispatchers / fieldset held by another module, a double primary-context
   release, a module-level cache in _bl / _bllib) survives the close.
2. Fix in test_g42d_builtin_lifetime_gpu.py / _bllib.py / scripts/g42d_child.py. If the root cause is in
   _streamlib.release_parent_context or conftest.py (shared), you may fix it there too, minimal, explaining why the old
   suite never hit it. Do not change any assertion, tolerance, test id or expected outcome.
3. Prove: `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite stream --gpu --task P5-T4m` (FULL,
   no -k): every test passes except the 10 G4.2d tests, which fail only by their stated mode (unknown key lifetime_s /
   no lifetime_s field). Also `-k legacy` on runloop is untouched (no need to run).
4. If collection changed: `orchestra/bin/run python tests/check.py freeze-ids stream`. Then
   `python3 -I orchestra/bin/verify_manifests.py freeze tests` and `... check` -> manifests OK. Do not commit.
**Files you may write.** tests/contract/stream/test_g42d_builtin_lifetime_gpu.py, _bllib.py, scripts/g42d_child.py,
_streamlib.py and conftest.py (step 2 condition only), tests/contract/expected_ids/stream.json, tests/MANIFEST.sha256.
**Rules.** Write / Edit tools ONLY for files (no heredocs, sed, or python patches: P5-T4l breached this); one command per
Bash call; Python via orchestra/bin/run; no lock.py; no probes outside check.py; a refused command: stop and report.
**Attempt budget.** 5 per signature. **Dependencies.** e5da1ba9. **Out of scope.** src/, contracts, other test files.
**Report.** Final message = section 8 report (root cause, fix diff summary, full-suite result file + counts, freeze /
check output). Saved as orchestra/reports/P5-T4m-test-engineer.md.
