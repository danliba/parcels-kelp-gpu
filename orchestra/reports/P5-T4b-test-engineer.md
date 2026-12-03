# P5-T4b Stream suite part 2: G5.3, G5.4, G5.7 — test-engineer (sonnet, medium)
Brief: briefs/P5-T4b-test-engineer-stream-g53-g54-g57.md (re-run P5-T4b2 after the first run was killed by the usage limit) · Main checkout · Commits: none (uncommitted)
Cost: first run (killed by the usage limit) unknown; re-run 326,219 tokens, 122 tool uses, 2,962 s (from the agent's returned usage)

## Result
DONE except freeze-ids (refused). 92 new tests: on main's stubs 81 fail or skip and 11 pass (regression locks /
static checks, explained below). Full stream stub-failures (147 tests): stub 52, assert 20, code 0, other 0, passed
64 (T4a 53 + 11), skipped 11 (all of G5.7, F-B absent).
- The killed run's 8 files were all overwritten from scratch and none was read first. All are used, so none is left
  to remove.
- One slip: a grep printed a few lines of the old files; they were not used.

## What changed
- tests/contract/stream/: _asynclib.py, _looplib.py, _boundarylib.py (new), scripts/g54_child.py.
- Test files, with new tests: test_g53_async_output (34), test_g53_stock_readable (4), test_g53_writer_error (28),
  test_g54_looped_run (15), test_g57_boundary_parity (11; skips naming F-B and ~/data/golden/p5/cpu_boundary/).
- conftest.py, _streamlib.py and check.py are unchanged. expected_ids/stream.json is unchanged (55); freeze-ids was
  refused.

## Tests
Stub-failures: ~/.orchestra-results/stream/0000000127-20261203T132942996198Z-ce07195ea0-dirty-main.json.

| File | stub | assert | code | skip | other | passed |
|---|---|---|---|---|---|---|
| test_g53_async_output | 32 | 0 | 0 | 0 | 0 | 2 |
| test_g53_stock_readable | 3 | 0 | 0 | 0 | 0 | 1 |
| test_g53_writer_error | 17 | 8 | 0 | 0 | 0 | 3 |
| test_g54_looped_run | 0 | 10 | 0 | 0 | 0 | 5 |
| test_g57_boundary_parity | 0 | 0 | 0 | 11 | 0 | 0 |

Passing on main:
- 4 static tolerance-entry checks.
- 4 planted-defect self-tests (file comparison; SK3-SK5 checks; checkpoint / table comparison; slot facts).
- The SK7 scenario arithmetic (CS1).
- test_ao6_the_file_is_closed_after_a_writer_error[3] and [7]: Phase 4's synchronous writer already closes the file.

Scratch dry runs (resolve_output_mode / kelp_output_stats faked in scratch drivers; src/ and tests/ untouched):
- The G5.3 plumbing works.
- The SK7 child at full scale ran in 268 s with ledger drift 0 and SK5 violations [], and the resume child matched.
- Host RSS drift 76.7 MB of the 100 MB allowed: thin headroom.
- Evidence in /home/danliba/oracle-scratch/p5t4b/.

Harness 0000000128: 76 / 77. test_g01_timing[data] warm 108.3 s ≥ 60 s ON A QUIET MACHINE. The `-k` rerun
0000000129 passed 3 / 3 (not evidence). Signature 3498641dc57f.

## Attempts
Signature 6a8fb0f64094: 1 of 5 (fixed). 3498641dc57f: 1 of 5.

## Refusals (not worked around)
1. Guard: a read-only `python3 -c ... open('.../golden/p5/gpu_ref/PROVENANCE.json')`, a false positive on a read.
   The step was dropped.
2. Auto-mode classifier ("Undermining Oversight"): `export ORCHESTRA_GPU_LOCK=held` (the single-file recipe in the
   P5-T4a brief). The agent used `check.py suite stream --gpu -k ...` and `lock.py gpu -- systemd-run ...` instead.
3. Auto-mode classifier ("Destructive or Unwanted Actions"): `cp tests/contract/expected_ids/stream.json <scratch> &&
   orchestra/bin/run python tests/check.py freeze-ids stream`. Not run.

Rule slip (self-reported): `python3` was called directly twice: one small text edit of a test file, and the refused
read above.

## Contract issues
1. Writer patch point for AO4 / AO6: the tests patch pyarrow.parquet.ParquetWriter.write_table. Confirm, or name a
   point.
2. F-B file names are unfixed (v1.78). _boundarylib assumes the F-W / F-C style: release*, *.parquet, state *.npz,
   and PROVENANCE code.tag / code.commit / files; BC9 counts under a key containing bc9 / boundary / count; the
   sampler named with its commit.
3. SK5 (3) is tested by a proxy. SK5 (4) (RETIRED == 0 after a write that needed room) is not testable without an
   accessor.
4. SK5 (5): next_id counts every id from creation, so written ids are taken from SL2 (release_step ≤ step_next − 1 + L).
5. BC9: the land and partial-bottom counts are not computed (they need S7's dry-ring rule and an element lookup with
   no public accessor). The code-pair counts and the OUTSIDE edge split are computed.
6. AO6: the test also requires a failure at the LAST write to surface from execute (an inference from AO4 and AO6).
7. SK7 layout (a) draw: the test draws by BC2's rule itself until bench/release_case2.py exists.
8. Day-0 sample: the first execute runs one step, so the 33 samples are days 0-32.
9. Case (ii): the last row group is empty; AO4 allows that.

## Out of scope, noticed
None beyond the above.
