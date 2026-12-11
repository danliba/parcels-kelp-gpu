# P5-T4o — test-engineer — G4.2e tests and the five closer checks (D-213 to D-216; contract v1.80)
**Goal.** Write tests/contract/gpu/test_g42e_reader_lifetime.py with T1-T5 exactly as MERGE_SPEC v1.80 (RL1-RL8, test
ideas, test map row G4.2e, as amended by P5-T1z), and add the one-line `ensure_reader_threads_stopped()` check (outside
any try / except, after the closer's own gc.collect(), before numba.cuda.close(); no close if it raises) to the five
closers: tests/contract/gpu/conftest.py and tests/contract/stream/conftest.py session fixtures,
_gpulib.release_parent_context, test_g44_soa.py (~l. 223), g44a_child.py (~l. 86) (D-215 (1) approved). Import the
check so a missing name fails the test, not the collection of unrelated tests (the stub lands with P5-B4b's merge;
until then the closers must still close as today: use getattr on parcels.gpu.device._device / interfaces, and the
check is called whenever the name exists). T1-T5 fail on today's code by the stated mode (AttributeError / no stub,
T3 names the closers until edited). The stuck reader is made through the read_record_host seam only (RT4 (iii)); no
logging fixtures, no instrumentation (D-211).
**Then** `check.py freeze-ids gpu`, `verify_manifests.py freeze`, `... check`. Do NOT run the gpu suite (heavy; the
conductor runs it on the merge). A collect-only run is fine.
**Files to read.** MERGE_SPEC v1.80 (end of file), RT4, CX5, AC3; DECISIONS D-212 to D-216; the five closer files;
tests/contract/gpu/test_g42_prefetch.py, _g42lib.py (the seam); orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff.
**Files you may write.** tests/contract/gpu/** and tests/contract/stream/conftest.py, _gpulib.py where it lives,
tests/MANIFEST, expected_ids. **Out of scope.** src, contracts, tolerances. Main checkout; do not commit (conductor
commits). One command per Bash call; Write / Edit only (no heredoc / sed edits); Python via orchestra/bin/run.
**Report.** orchestra/reports/P5-T4o-test-engineer.md (section 8).
