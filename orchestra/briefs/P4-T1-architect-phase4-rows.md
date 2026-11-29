# P4-T1a/b — architect — Phase 4 contract rows (DRAFT for the human), main checkout

Two sessions on this one brief:
- P4-T1a does part A.
- P4-T1b does part B. It reads what part A wrote and extends it.

Phase 4 is the GPU port (ORCHESTRA.md section 7), with gates:
- G4.1: GPU trajectories match the Phase 2/3 CPU build within tolerances.yaml, under the GPU math mode.
- G4.2: same seed gives bit-identical reruns per particle id; RNG draws identical on CPU and GPU.
- G4.3: a static list of every float64 op in device code; only approved ones.
- G4.4: peak VRAM within the contract budget on 6 GB; auto-sizing reports its choice.
- G4.5: longest kernel launch < 0.5 s, with JIT compile reported separately.
- G4.6 (R): first speed number, benchmark case 1.

Hardware: RTX 2060 6 GB (Turing) under WSL2. Host memory (D-098): 11 GiB RAM, 3 GiB swap.

Drafting rules:
- Everything is a DRAFT until the human approves (checkpoint 1).
- Mark new rows "draft".
- Put every real choice in a new OPEN item (continue from OPEN-48), with options, consequences and a recommendation.
- Log the drafts as D-099 (part A) and D-100 (part B) "pending".
- Pure clarifications of existing rows (D-054) may be written directly and listed.
- Do not change any existing number, tolerance or gate. Do not edit tests.

Decided by the human: write these as rules, not OPEN items.
1. D-084: the GPU step does per-particle time interpolation inside the kernel from two snapshot records kept on the
   GPU, and the next record is prefetched in the background while the GPU computes. It does NOT port `_stage_vels` /
   `_blend_record` (the full-field blend, P3-P1 / D-083).
2. D-095: the prefetcher and all device code are our own, built with numba-cuda. There is no code or dependency from
   Wyatt Sieminski's fork (no PyTorch, no CuPy). That fork is reviewed only (its PyTorch prefetcher, read for ideas) and
   is a G4.6 comparison candidate, pinned at bc714add (D-087). A comparison run needs a separate environment, and
   creating it is a human checkpoint (ORCHESTRA section 10 item 4).
3. D-098 (2): all timing and benchmarks use a monotonic clock (time.perf_counter for durations, time.monotonic for
   intervals). Wall-clock time is never used for a duration or an interval, and is allowed only as a label. G4.5 launch
   times are measured with CUDA events or perf_counter around a synchronised launch: say which.
4. D-085 / STATUS Phase 4 inputs 6 and 7: a 10 M-particle stress run on the RTX 2060 is a separate REPORT (time per
   simulated day, VRAM, output bytes per particle per output step). It is not a change to G4.4 unless the human decides
   so. The compact-state target is ≤ 150 bytes per particle on the GPU, so that 10 M fit in 6 GB, with batch processing
   as the fallback.
5. D-074 (3) / STATUS input 3: startup time (cold and warm Numba cache, setup) goes in the G4.6 report and the bench
   JSON. Input 2: persisting the converted mesh and the step mesh across runs is a candidate (OPEN item if it changes
   behaviour).

Facts from the conductor's survey. Verify them before relying on them.
- No GPU code exists. src/parcels/gpu/step/_cpu.py (NumPy driver: build_step_mesh :180, find_elements :281,
  _stage_vels :341, _interp :371, kelp_rk4_step :419), _cgrid.py and _search.py (CPU @njit) are the CPU build.
  src/parcels/gpu/_wfield.py is NumPy. There is no @cuda.jit anywhere in src/. There is no RNG implementation; only the
  contract (v1.15 G1-G6).
- Already contracted:
  - v1.15 RNG G1-G6;
  - v1.17 GPU math mode M1-M8 (D-042);
  - v1.19 memory budget B1-B6: 2.5 M slots, ≤ 140 B/slot, ring depth 4 (min 3), peak VRAM ≤ 4.5 GB, auto-sizing;
  - v1.20 item 1: the G4.1 day-10 metric;
  - v1.24 K10: CPU math mode;
  - v1.27: the CUDA build implements the same five step names in a module the Phase 4 contract names;
  - v1.31 TR1-TR5: tracer room;
  - v1.34 CK12: CPU checkpoint -> GPU resume to G4.1 tolerances; GPU restart in G4.2;
  - v1.13 / v1.14 I5: device SoA, id-keyed sorting and RNG;
  - OPEN-33 (B6 auto-sizing is Phase 4) and OPEN-35 (device SoA): deferred to Phase 4.
- tolerances.yaml already has P4 G4.1 (per_step, day10, w_field) and G4.2 (rerun_bit_identical, rng_hash_uniforms,
  rng_normals); the test file names there are proposals. gates.yaml has no P4 group, and no gate uses gpu: true.
- Environment: numba 0.68.1, numba-cuda 0.30.4 (cu12), CUDA toolkit wheels 12.9 in the default env (pixi.toml:62-72).
  Driver and CUDA versions are not recorded anywhere yet.
- P0-AUDIT L-8: once the fork initialises numba.cuda at import, every suite opens a CUDA context outside the GPU lock.
- bench/: there is no fork_gpu contender yet. env_block lacks driver, CUDA, numba-cuda, GPU name, VRAM peak, model ids
  and the JIT split.
- RISKS: R-009 (knife-edge S3, status flip under GPU math), R-010 (KELP metric factor, kept by bit-identity; the G4.1
  reference is the CPU build), R-011.

Carried items to place (from PHASE-P3.md "Issues carried forward" and P3-AUDIT.md):
- A7-2: evidence ordering in check.py uses the wall-clock file-name stamp. Propose a rule (e.g. a monotonic or sequence
  field), for the test-engineer.
- A9-2: peak_rss_mb is a single process, not the process tree. For G4.4, say how VRAM peak is measured.
- N9-1: the kelpstep RSS rise after P3-B2a. Profile it before the GPU memory work, or say why not.
- A1-4: "a later call starts at the run clock" (text).
- A6-2: removing parallel=True from a listed function is not enforced by a test.
- A3-1: the CK12 test is vacuous (assert calls >= 1). Give it a real G4.2 / CK12 row.
- A3-3: resume cross-checks (text or OPEN).
- MP1 stale wording: runloop and output are not named under "Heavy now" (P4-T0 note; text).

Part A (P4-T1a). A new part "## Contract v1 (Phase 4 rows)" at the end of MERGE_SPEC.md, with v1.46 open items, then rows:
1. The device module: name and layout (v1.27 binding rules), the five step names on the GPU, the host/device boundary.
   Interface stubs (signatures + docstrings, NotImplementedError bodies) in a new src/parcels/gpu/cuda/interfaces.py (or
   the name you choose).
2. The fused step kernel: what one launch does (search, interpolation, RK4 stages, status), the per-particle time
   interpolation from two device records (D-084), and the math mode as applied to it (v1.17 M1-M8: how FMA contraction
   is disabled in numba-cuda 0.30 and how a PTX scan proves it). G4.3: the float64 op list and its static check.
3. Device SoA and compact state: the field list with bytes per particle against B2 (140 B) and the 150 B target;
   slots, compaction and sorting by id (v1.14 I5); OPEN-35.
4. Record transfer and prefetch (D-084, D-095): two-record (or ring, v1.19 B3/B4) device buffers, a background
   host->device copy on a separate stream overlapping compute, pinned host memory, synchronisation, and what happens
   when the prefetch is late. Relation to Phase 5's ring (G5.1/G5.2): Phase 4 does the minimum D-084 needs.
5. Memory and auto-sizing (B6, OPEN-33): how capacity and depth are chosen, how peak VRAM is measured (G4.4), and the
   10 M stress report (input 6) as a report row.
6. RNG on the device (v1.15): the same draws on CPU and GPU (G4.2); uint64 pitfalls.
7. CUDA context and locks (L-8): when numba.cuda is initialised, so non-GPU suites do not open a context; the gpu lock
   for GPU suites.
8. Restart across devices (CK12, A3-1).

Part B (P4-T1b):
9. The G4.1 comparison: reference = the CPU build at gate-P3 (R-010). R-009: how status codes are compared on the
   knife-edge. Which fixtures and horizons (per_step, day10, w_field); NaN handling.
10. G4.2 rerun identity per id; G4.5 launch timing (monotonic, JIT reported separately); G4.6 report contents
   (benchmark case 1, contenders including the Wyatt fork at bc714add as an optional contender subject to the
   environment checkpoint, startup cold/warm, the env-block fields ORCHESTRA section 7 requires, model ids).
11. gates.yaml P4 group (G4.1-G4.6: kind, suite(s), test prefixes, gpu: true where needed, notes); new suite name(s) and
   heavy flags; tolerances.yaml P4 completed (fix the proposal file names); any new P4a carried-test rows (A6-2, A7-2).
12. Oracle fixtures needed (probably none new: the CPU build is the reference; say how the CPU reference outputs are
   produced and frozen).
13. A gate map table and a BUILD split (proposed task list, with numerics-engineer's fused kernel on opus per ORCHESTRA
   section 3; prefetcher; auto-sizing; bench fork_gpu; check.py items).

Files to read: orchestra/briefs/_common.md; ORCHESTRA.md sections 3, 6, 7 (Phase 4, Phase 5, Benchmark), 9 (locks);
orchestra/STATUS.md "Phase 4 design input list"; orchestra/reports/PHASE-P3.md, P3-AUDIT.md, P3-P1-perf-runner.md,
PHASE-P2b.md; orchestra/DECISIONS.md D-042, D-074, D-083..D-098, OPEN-33, OPEN-35; orchestra/RISKS.md;
MERGE_SPEC.md header, change log, v1.13-v1.20, v1.24 K10, v1.27, v1.31, v1.34 CK12, v1.37, v1.45 (grep headings);
gates.yaml header + P3 + suites; tolerances.yaml header + P4; src/parcels/gpu/step/{interfaces,_cpu,_cgrid}.py
(signatures, not bodies); src/parcels/gpu/interfaces.py; bench/README.md, bench/bench.py (env_block).
Files you may write:
- orchestra/contracts/{MERGE_SPEC.md,gates.yaml,tolerances.yaml};
- src/parcels/gpu/**/interfaces.py (new stubs only; pure Python, no numba.cuda import at module import time);
- orchestra/DECISIONS.md (D-099 / D-100 pending, D-054 clarifications).
Tests that must pass: none run by you (you have no Bash). The YAML must stay parseable, in the existing style, and the
stub modules must import; the conductor checks both.
Attempt budget: one session per part. Dependencies: P4-T0 and P4-T0b committed.
Out of scope: implementation, tests, fixtures, streaming beyond D-084's minimum (Phase 5), biology (Phase 6).
Report: final message (the conductor saves orchestra/reports/P4-T1a-architect.md / P4-T1b-architect.md). Include:
- the rows written, with line numbers;
- OPEN items with options and a recommendation;
- D-054 clarifications;
- what part B must do (part A only);
- the BUILD split (part B).

## Addendum for part B (human, 2026-11-29; added after P4-T1a started)
Decided; write these as rules.
A. A6-2 / D-091 (D-092 interpretation (1) is REVERSED by the human; to be recorded as D-101): removing parallel=True from a
   function on the v1.45 PA1 allow-list must FAIL the AU1 test, exactly like adding parallel=True to an unlisted
   function. Amend v1.45 PA1 / the AU1 row accordingly. Mark it as a TEST CHANGE for Phase 4: the test-engineer edits
   tests/contract/kelpstep/test_g21a_math_mode.py, then re-freezes. List it in the gate map, the BUILD split and the gates.yaml
   P3a G2.1a note (text). It is not an OPEN item.
B. STATUS "Phase 4 design input list" items 9-13 (from the P3 audit):
   9. N9-1: kelpstep memory rise profile before the GPU work (perf-runner first; schedule it in the BUILD split);
   10. season-scale bookkeeping (run.lookup per step, np.isin on the queue per write, the queue copy per release write):
       the GPU run-loop design must avoid O(N) host work per step (id-keyed device structures); row(s) + OPEN only if a
       real choice;
   11. capacity-sizing guidance for season runs (SL5/SL8/CK11, no growth path): a documented formula, tied to B6;
   12. A1-2: execute refuses a kernel list that mixes the KELP path and the stock path on one set (ValueError at execute,
       naming the set and the kernels); a contract row + test row;
   13. A7-1: check.py records AND rejects ORCHESTRA_FORK_PACKAGE, ORCHESTRA_LOCKDIR, ORCHESTRA_PIXI_ENV (and rejects
       ORCHESTRA_RESULTS) in gate evidence; a P4a carried-test row for the test-engineer. Changes inside orchestra/bin are the human's.
   Item 14 (A3-2: hash forcing and W on resume) is Phase 5: mention it in the part's "deferred" list only.
C. Item 13 (A7-1), human 2026-11-29: the record-and-reject must be done ENTIRELY in tests/check.py, so nothing in
   orchestra/bin changes. The conductor's feasibility check: every override is visible to check.py.
   - ORCHESTRA_FORK_PACKAGE, ORCHESTRA_LOCKDIR, ORCHESTRA_PIXI_ENV and ORCHESTRA_RESULTS are environment variables that
     check.py inherits from orchestra/bin/run: record their values (or "unset") in every results JSON, and reject_reason
     refuses a record where any is set.
   - Independent checks that make the silent paths harmless:
     - check.py verifies itself that `parcels` imports from <checkout>/src (pytest_results.py:24-27 skips this check
       silently when the import fails);
     - lock.LOCKDIR equals ~/.orchestra-locks (check.py already imports lock);
     - sys.prefix equals <main>/.pixi/envs/default (orchestra/bin/run:16).
   - The harness scratch-clone tests set ORCHESTRA_FORK_PACKAGE on purpose (tests/contract/p0lib.py:28). The row must
     keep those inner runs working: they are not gate evidence, so rejection there only means "not evidence".
   Write the row so. If you find any part truly impossible in check.py alone, say exactly which orchestra/bin file:line
   must change and why, as an item for the human. Do not propose an orchestra/bin change otherwise.
D. Design input 15 (human, 2026-11-29; decided, write as rules; DECISIONS D-103). Leave room for Phase 6 biology
   (Ichthyop-style growth, lethal temperature, vertical migration, random dispersion). No biology is built in Phase 4.
   (1) The fused step kernel (v1.48) has a hook for per-particle biology in the same pass. Define:
       - where in the pass it runs (after the RK4 position update, before status / output?);
       - what it may read and write;
       - how it is compiled in or out, so Phase 4's parity path is unchanged (G4.1 / G4.3 unaffected when absent);
       - how it draws random numbers (v1.15 keys; a component id range reserved for biology).
   (2) Temperature as a tracer kept on the GPU and prefetched like U/V/W:
       - extend v1.50's record buffers and prefetch;
       - extend v1.31 TR1-TR5;
       - plan the memory (v1.19 B3 counts T and S: 146 MB) in v1.51 auto-sizing, even if Phase 4 does not load T.
   (3) Reserve about 24 bytes per particle for biology fields and RNG state within the <= 150-byte budget:
       - update v1.49's per-particle byte table and the OPEN-49 framing;
       - write it as a dated amendment of part A's rows, as the part-B marker allows.
   Add a test or report row only where Phase 4 can check it, e.g. a no-op hook leaves G4.1 bit-identical, or the byte
   table sums to <= 150 B.
