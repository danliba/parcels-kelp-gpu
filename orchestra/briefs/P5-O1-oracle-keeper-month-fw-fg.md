# P5-O1 — oracle-keeper (sonnet, medium) — P4b month golden, fixtures F-W and F-G (F-B deferred)

**Status: READY (2026-12-02).** Phase 5 contract approved and committed (e93d616a; D-160..D-162). Step 3 REFERENCES.
F-B is NOT in this task: it needs bench/release_case2.py, which is built in P5-I1 (BUILD split dependency; the conductor
asks the human how to sequence it).

**THIS IS THE FIRST GPU TASK OF THE ORACLE-KEEPER ROLE (MERGE_SPEC v1.78 F-G).** GPU runs only under
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- ...`; one GPU run at a time; never at the same time
as a heavy CPU run of yours.

**Goal, in this order.**
1. P4b month golden ~/data/golden/p1/fixw/W_2013-10fc_peru.nc (D-027; MERGE_SPEC ~l.1136-1142 "fixw/" listing; v1.7 L4;
   D-042 / D-045): Fix_W as written for all 31 M31 records, same variables / dtypes / attrs / NaN rules as the existing
   day file fixw_20131001_peru.nc, produced by extending oracle/fixture_fixw.py (or a new oracle/fixture_fixw_month.py
   sharing its code) through `orchestra/bin/run-oracle`. Self-check: record 0 of the month file equals
   fixw_20131001_peru.nc bit for bit on every variable (NaN positions included). Expected size ~3.7 GB (31 x 118 MB):
   approved by the contract; stop and ask if it exceeds 5 GB.
2. F-W ~/data/golden/p5/cpu_wrap/ (v1.78 F-W; v1.69 FW1-FW7, v1.70 RW1-RW4): CPU build at tag gate-P4: (1) the p0
   golden 10k set released at t = 2,419,200 s, cycle mode to t = 2,937,600 s, outputs every 4 h (Parquet + kelp_state
   at the end), continuity + residual; (2) the CPU record-build order (`kelp_record_builds` sequence) of that run and of
   the stop-mode backward run day 12 -> 8; PROVENANCE incl. the F-C-style self-check "CPU build gate-P4 == gate-P3
   per_step bitwise" (compare with ~/data/golden/p4/cpu_ref per_step, which was built at gate-P3). If the gate-P4 build
   cannot run cycle mode across the wrap (feature not present at gate-P4), STOP and report: do not patch code.
3. F-G ~/data/golden/p5/gpu_ref/ (v1.78 F-G): GPU build at tag gate-P4: the G4.1 day10 W10 10k run's output and final
   kelp_state, the G4.2 restart case (i) final state, the GPU RNG uniforms of F-R's keys (~/data/golden/p4/kelp_rng);
   PROVENANCE: commit, tag, GPU name, driver, CUDA, numba, numba-cuda versions (I9-1). Run them as the frozen P4 tests
   do (tests/contract/gpu/_gpulib.py, _g42lib.py, test_g41_trajectory.py, test_g42_restart.py case (i), test_g42_rng.py;
   MERGE_SPEC v1.58, v1.59). Self-check: a second GPU run of the day10 case equals the first per particle_id bit for
   bit (G4.2), and the day10 output is within P4.G4.1 day10 of F-C (~/data/golden/p4/cpu_ref).
4. Freeze: `python3 -I orchestra/bin/verify_manifests.py freeze golden` (main checkout), then `... check`: only the 3
   known tests-scope contract mismatches (MERGE_SPEC, gates, tolerances; re-frozen later by the test-engineer) may remain.

**Worktree (created by the conductor; do not remove):** /home/danliba/bench-runs/p5o1/wt-gate-P4 (detached at tag
gate-P4, 667b2634). Fork runs: cd into it, then `.../wt-gate-P4/orchestra/bin/run python /home/danliba/parcels-gpu/oracle/<script>.py ...`;
the script asserts `parcels.__file__` lies under the worktree's src/ (as oracle/p4_cpu_reference.py does).

**Memory and machine (D-107; host 10 GB RAM + 8 GiB swap).** Heavy CPU runs (Peru mesh, `execute`):
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G <run> python ...`.
GPU runs: the same cap, wrapped in `lock.py gpu --`. Exit 137 = cap hit: stop and report; do not raise the cap. One heavy
run at a time, foreground. Timing, if recorded: monotonic clock.

**Files to read.** orchestra/briefs/_common.md; orchestra/briefs/P4-T2-oracle-keeper-fc-fr.md (precedent);
orchestra/reports/P4-T2-oracle-keeper.md; MERGE_SPEC.md: v1.78 fixture table (grep "| F-W"), v1.69, v1.70, v1.58, v1.59,
v1.65, the fixw listing near l.1136 and v1.7 L4; tolerances.yaml P4b.G1.4b, P4.G4.1 day10, P5.G5.1;
oracle/fixture_fixw.py, oracle/fixw_mesh.py, oracle/p4_common.py, oracle/p4_cpu_reference.py, oracle/p4_kelp_rng.py,
oracle/golden_provenance.py; ~/data/golden/p1/fixw/PROVENANCE.json, ~/data/golden/p4/*/PROVENANCE.json;
tests/contract/gpu/_gpulib.py, _g42lib.py (read only, to reproduce the run setup).

**Files you may write.** /home/danliba/parcels-gpu/oracle/ new scripts (fixture_fixw_month.py, p5_cpu_wrap.py,
p5_gpu_ref.py, optional p5_common.py); ~/data/golden/p1/fixw/W_2013-10fc_peru.nc (+ PROVENANCE update as a new file
PROVENANCE_month.json); ~/data/golden/p5/** (new files only); tests/golden/MANIFEST.sha256 (via freeze); scratch in
/home/danliba/oracle-scratch/p5/ or /home/danliba/bench-runs/p5o1/ (not in the worktree's tracked files).

**Contract sections.** v1.78 F-W, F-G; v1.69-v1.70; v1.58-v1.59; v1.65; D-027, D-042, D-045.
**Tests that must pass.** Every self-check above, recorded in PROVENANCE; `verify_manifests.py check` with no golden
mismatch after the freeze.
**Attempt budget.** 2 full builds per item with distinct failures, then stop and report.
**Dependencies.** Contract commit e93d616a; tag gate-P4 (worktree above). No Phase 5 code (none exists yet).
**Out of scope.** F-B; tests/, src/, bench/, contracts; removing worktrees or files; patching the gate-P4 code.
Questions go in the report (test-data-only details: the conductor decides, D-010).

**Report.** Final message (ORCHESTRA section 8 template; saved by the conductor as orchestra/reports/P5-O1-oracle-keeper.md):
every file with size and sha256; each self-check with numbers; run times and peak RSS of heavy runs; GPU environment;
the freeze output; open questions.
