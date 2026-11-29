# P4-I1a2 — integration-engineer (sonnet, high) — P4-I1a follow-up: resume line device=, SB3 copy (D-128)

**Where.** Amended 2026-11-29 (D-129): a worktree-isolated agent can only work in its own worktree.
1. Your own worktree branches from main. FIRST, in your own worktree, run
   `git merge --no-ff worktree-agent-a1dd3815507bb09c5`. That branch is at a9819172: the P4-I1a commit cfdea965 with
   main 4be71dc2 merged in. It brings _device.py, the kelp_device work, P4-B1 and the P4-T4i test fixes into your
   worktree.
2. Expect no conflicts: main has moved on only in orchestra/ since then. If there are conflicts, stop and report.
3. Then do the work below and commit on your own branch. The conductor merges your branch, which contains P4-I1a.

**Goal.**
1. **Resume line (D-128 (2)).** `resume_from_checkpoint` logs the resume INFO line in the form of v1.34 CK11's
   amended test idea / v1.54 RD2 (with `device=<value>`), exactly as the P4-T4i-fixed
   tests/contract/runloop/test_g33_resume.py asserts. The resumed run's C6 line keeps ending with `device=`.
2. **SB3 (D-128 (4)).** The two runloop SB3 tests (test_g31a_host_bookkeeping.py) fail only on four `ndarray.copy`
   calls of 7,273,500 elements at src/parcels/kelp/_conversion.py:261 (`decode_land` returns `values.copy()`), during
   the record builds at steps 72 and 144.
   - Remove that copy from the run path, if every result and the conversion suite stay unchanged. Either decode_land
     stops copying when no caller mutates its result, or the run path's record build uses a non-copying path.
   - Check every caller of decode_land for mutation of the returned array.
   - Check the conversion and wfield tests for any aliasing assertion.
   - If decode_land's contract (MERGE_SPEC v1.21 L1-L5, the conversion rows) requires a fresh array, or a caller needs
     one, STOP and report: that is a contract question for the human (SB3 vs decode_land). Do not change a test or
     the contract.
3. **SB2 (2) (optional, only if small).** The per-particle queue flag instead of `np.isin` against the queue per write
   in `kelp_output_codes`. If it is not needed for SB3 and not small, leave it for P4-I1b and say so.

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
- orchestra/reports/P4-I1a-integration-engineer.md.
- DECISIONS D-121, D-122, D-128.
- MERGE_SPEC CK11, RD2, SB2, SB3, the decode_land rows (L1-L5, conversion interfaces).
- src/parcels/kelp/interfaces.py (decode_land docstring).
- The tests named above.

**Files you may write** (in that worktree):
- src/parcels/kelp/run/_run.py;
- src/parcels/kelp/io/_io.py;
- src/parcels/kelp/_conversion.py.

No interfaces files, no tests/, no contracts.

**Checks** (in that worktree, orchestra/bin/run, task id P4-I1a2), each heavy suite alone under the machine lock:
- `tests/check.py suite runloop --task P4-I1a2` and `suite output`, once each;
- `suite conversion` once if you touched _conversion.py;
- `suite kelpstep` once at the end.

Expect:
- runloop 116/116;
- output 80/80;
- conversion all;
- kelpstep everything except the known out-of-scope three:
  - test_g23b_mixed_paths x2 (MX1, P4-I1b);
  - test_cx2 (P4-B2's module).

While a heavy run waits for the lock, start no light runs (D-117). No `gates`.

**Attempt budget.** 5 failing runs per signature; at most 2 runs per suite.
**Dependencies.** The P4-I1a branch with main merged in (the conductor states the merge commit in the spawn message).
**Out of scope.** Everything of P4-I1b (the GPU branch, the prefetcher, MX1, device resume, bench).
**Commits.** Commit on the branch. No Co-Authored-By trailer (CLAUDE.md).
**Report.** Your final message is the report (section 8 template). Include the commit hash, the suite results files,
the decode_land change and its caller check, and anything left for P4-I1b. Hand it back exactly once.
