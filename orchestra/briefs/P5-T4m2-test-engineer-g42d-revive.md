# P5-T4m2 — test-engineer (sonnet, medium) — G4.2d context fix, attempt 2 (D-210)

**State.** P5-T4m (orchestra/reports/P5-T4m-test-engineer.md) reproduced the failure with
`-k "g42b or g42d or g43a"` (12 failed: 10 G4.2d by stated mode + 2 g43a cuda.jit tests with
CUDA_ERROR_CONTEXT_IS_DESTROYED); `g42b or g43a` and `g42d or g43a` pass. Its first fix (context_is_live guard in
_streamlib.release_parent_context) did not help. A temporary debug-logging fixture was REFUSED by the permission system:
do not add debug / logging fixtures, probes or instrumentation of any kind, and do not retry that in another form.
**Do (main checkout, Write / Edit tools only for files, one command per Bash call):**
1. Revert P5-T4m's unproven edit: restore tests/contract/stream/_streamlib.py to its committed content (remove the
   `import sys` it added and `context_is_live`, restore release_parent_context). Use Edit, not git.
2. Fix (P5-T4m's proposed alternative): after the G4.2d children, leave the parent in the state the suite's other tests
   expect: e.g. a helper in _bllib.py that, once a child finishes, calls `parcels.gpu.cuda._context.ensure_live_context()`
   and then re-activates the context the way the suite's existing tests do after S.run_child (read how g42b / g43a /
   conftest restore it; reuse that, do not invent driver calls). Apply it in BL.run_python_child and the legacy resume
   path. No assertion, tolerance, id or expected outcome changes.
3. Check with `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite stream --gpu --task P5-T4m -k "g42b or g42d or g43a"`
   -> only the 10 G4.2d tests fail (stated mode). Then the FULL suite (no -k): every test passes except those 10.
4. freeze-ids stream only if collection changed; `python3 -I orchestra/bin/verify_manifests.py freeze tests`; `... check`.
   Do not commit.
If the fix does not work within the budget, stop and report (no further theories by instrumentation).
**Files you may write.** tests/contract/stream/_streamlib.py (revert only), _bllib.py, test_g42d_builtin_lifetime_gpu.py,
scripts/g42d_child.py, expected_ids/stream.json, tests/MANIFEST.sha256.
**Attempt budget.** signature 28e8b36c10e7 has 2/5 used; 3 left. **Report.** section 8; saved as an addendum to
orchestra/reports/P5-T4m-test-engineer.md.
