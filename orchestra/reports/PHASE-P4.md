# Phase 4 — GPU port: fused device step, device run path, G4.1-G4.7 and P4a: PASS-WITH-ISSUES (proposed; human checkpoint)

Date: 2026-11-29 .. 2026-12-01.
Agents: architect, test-engineer, oracle-keeper, numerics-engineer (opus for P4-B2c2 / B2c3 / B4 per section 3),
integration-engineer, perf-runner, gate-auditor ×2, conductor. Task reports: orchestra/reports/P4-*.md (51).
Cost: about 7.1 M agent tokens returned (6.73 M in the task reports' Cost lines + audit 379,605: P4-AUD1 186,965,
P4-AUD2 192,640). Not returned / not recorded: P4-I1a2.
Decision: the gate is the human's (ORCHESTRA section 10 item 3). gate-P4 is NOT tagged yet; proposed tag: the commit
carrying this report (gates ran at 5d05285c, the code and test head).

## Gate table
Generated: PHASE-P4.generated.md. Gates computed by `check.py gates P4a` / `gates P4` at the clean 5d05285c, no
overrides, all expected ids (audit item 7). Later commits: orchestra/ only, plus the bench/ adapter wyatt_gpu (06aa7879;
the auditor re-applied the frozen clock scan at HEAD: 0 findings; no gpu re-run needed).

| Gate | Kind | Result | Evidence |
|---|---|---|---|
| G4.1 trajectory, edge codes, run path, resume | P | PASS | gpu seq 75 (263/263) |
| G4.2 rerun, restart, prefetch bit identity | P | PASS | gpu seq 75 |
| G4.3 launch shape, math mode (PTX / IR scans), RNG | P | PASS | gpu seq 75 |
| G4.4 SoA, VRAM plan = ledger, GS1 | P | PASS | gpu seq 75 |
| G4.5 launch time, JIT, clock scan | P | PASS | gpu seq 75 |
| G4.6 first speed number, bench case 1 | R | acceptable (conductor) | orchestra/perf/P4-G4.6-bench-case1.md, P4-G4.6-benchmark.png |
| G4.7 10 M stress | R | acceptable (conductor) | orchestra/perf/P4-G4.7-stress.md |
| P4a G0.1b, G0.6b, G0.1c | P | PASS | harness seq 76 (72/72) |
| P4a G2.1b, G2.3b | P | PASS | kelpstep seq 77 (218/218) |
| P4a G3.1a, G3.3a | P | PASS | runloop seq 78 (116/116) |
Gate files: ~/.orchestra-results/gates-P4-5d05285c61.json, gates-P4a-5d05285c61.json.
VERIFY (P4-V1): data 35/35, mesh 13/13, conversion 183/183, wfield 84/84, output 80/80 (seq 79-83), no failures or skips.

## Numbers
- G4.1 day 10 (GPU vs CPU): 8,998 / 9,000 positions bit-identical; h max 3.95e-10 m (limits 0.1 / 1 / 10 m); v all 0;
  status codes identical. The 2 non-identical: a last-bit difference of libdevice cos vs the CPU's (OPEN-84).
  per_step 9,000 / 9,000 bit-identical; CPU -> GPU resume day 10 all 0.0.
- G4.3: 10 kernels / 12 signatures; 30,108 float instructions read, 0 forbidden.
- G4.4: ledger peak 610,713,468 B = plan (GS1: 2.5 M capacity x 47 B + 4 x 117,539,760 ring + 23,054,428 static).
- G4.5: longest launch 0.128 s (< 0.5 s); JIT cold 19.3 s, warm 0.46 s.
- G4.6 (execute_s, ns per particle-step):
  | N | fork_gpu | fork_cpu | stock (1 core) | KELP (all cores) | GPU over fork CPU |
  |---|---|---|---|---|---|
  | 1k | 11,379 | 253,982 | 27,956 | 157,138 | 22.3x |
  | 10k | 1,325 | 26,844 | – | – | 20.3x |
  | 100k | 276 | 4,379 | 4,987 | 3,500 | 15.9x |
  | 1M | 178 | 2,320 | – | – | 13.0x |
  | 2M | 175 | 2,301 | – | – | 13.2x |
  Crossover N <= 1k (GPU faster at every N). GPU over KELP: 13.8x (1k), 12.7x (100k). Stock / KELP re-runs vs G0.3:
  0.93-0.98 (clock mix perf_counter vs time.time, N9-2, stated in the figure caption).
- G4.7: 10 M x 2 days ok, 155.4 s per simulated day; VRAM 1.08 GB (108 B / particle = plan) of 6.44 GB; host RSS 6.21 GB.
- Wyatt Sieminski's fork (comparison only, not gated; torch 2.14.1+cu126, bc714add): fork_gpu faster by 6.4x (1k),
  5.7x (10k), 2.6x (100k), 1.8x (1M), 1.7x (2M). Different scheme (stock AdvectionRK4_3D as eager torch ops) — not
  like for like. Its 1k x 1 day output equals stock Parcels at float32 output precision.

## What was built
- parcels.gpu.cuda: the fused KELP RK4 3-D step as one numba-cuda kernel (exact C-grid, partial cells, in-kernel time
  blend FK4), float64 throughout with explicit _rn libdevice helpers (FK9-FK11), the device RNG (hash, uniforms,
  normals), W on the device (continuity / file / surface fix), the find-elements kernel, the SoA scatter.
- parcels.gpu.device / kelp run and io: device run API, prefetch ring with pinned memory on a copy stream, VRAM plan and
  ledger, CPU <-> GPU resume, rerun / restart bit identity, one row group per write (O1).
- parcels.gpu.cuda._context: repairs for numba-cuda 0.30.4 / cuda-core 1.2.2 after numba.cuda.close() (live context,
  kernel reload, reset hook).
- bench/: fork_gpu and wyatt_gpu contenders; WF3 environment outside the repo (7.9 GB).

## Report gates: findings and proposed decisions
- G4.6: acceptable. Every BR3 field is present except a cold-cache fork_gpu JIT / startup figure and agent model IDs (audit
  I8-2). The bench case 1 release (30 points round-robin, no diffusion: 30 groups of identical trajectories) makes the
  absolute GPU numbers a best case; caveat added to the report (audit I8-1, the one major issue, fixed in text).
- G4.7: acceptable. AS6 precheck passed; caveat added: the 141 MB output is a compression artefact of the repeated rows;
  uncompressed 3.64 GB, in line with the AS6 estimate. Missing: BH6 dry plans, BH7 table, measured SB1 (audit I8-3).

## Audit (orchestra/reports/P4-AUDIT.md): PASS-WITH-ISSUES
0 blocker, 1 major (I8-1, addressed above by the report caveats), 16 distinct minor. Gates pass on clean evidence;
manifests OK; tolerances.yaml has no numeric change; gates.yaml only the approved heavy flags (D-097) and kelpstep peak
(D-111); 14 frozen-test changes since be7ad1e5 classified, the 3 looser ones each by an approved decision.
Minor issues and proposed owners (Phase 5 unless said):
- I1-1 fastmath on float64 kernels visible only to the source scan -> test-engineer: a kernel-option check.
- I1-2 day-10 thresholds ~1e9 x the achieved; bit-identical count not gated -> architect: consider gating
  n_bit_identical (contract question for the human).
- I2-1 context repairs rely on numba-cuda / cuda-core private internals; pixi.toml says >=0.30 -> pin exactly
  (numba-cuda ==0.30.4, cuda-core ==1.2.2) and assert the version at import (infra change: human).
- I2-2 the reset hook also fires on a direct Context.reset(), dropping later frees silently -> numerics: act only on
  the close path; plus a test.
- I2-3 gpu suite order independence shown only for the canonical order -> test-engineer: one shuffled-order run.
- I3-1 the O1 fix changes stock Parcels' row-group layout for writes > 1,048,576 rows (values unchanged) -> record a
  decision (proposed: accept) and add a stock-path test.
- I4-1 / I5-1 post-freeze test changes not stub-run; two hand-edited MANIFEST lines (hashes verified) -> stub-run them
  at the next freeze.
- I5-2 no gated check that every device allocation goes through the ledger -> source scan for cuda.device_array outside
  _ledger.
- I6-1 conductor / architect decisions awaiting ratification (below).
- I7-1 check.py counts an xfail outcome as a pass -> test-engineer (no xfail exists today).
- I8-2 / I8-3 missing perf fields -> Phase 5 benchmarks.
- I9-1 launch time and the Windows TDR margin measured only on the 30-point release; no driver / GPU field in results
  -> Phase 5 (spread release; record driver and GPU).
- I10-1 seven task records reconstructed or stop notes; I10-2 40 commits gate-P3..HEAD carry Co-Authored-By trailers
  (none from 06aa7879 on, D-155); I10-3 the wyatt_gpu worker inherits our PATH / CONDA_PREFIX, the P4-P1b driver.sh is
  outside the repo, and the guard's over-blocking pushes agents to scripts.

## Issues carried forward (owner, phase)
See the list above (Phase 5). Plus from STATUS: the Phase 5 design input list (items 1-6: October 2013 forcing only,
release-rate peaks, the ~100-day looped soak, grid backend interface, GPU performance work 2-3x with profiling first).

## Decisions made
D-095 .. D-155 (orchestra/DECISIONS.md). Ratified by the human so far: D-101, D-126, D-132..D-141 (D-142), and the
answered OPENs. For ratification (audit I6-1): D-106, D-112..D-115, D-119, D-120 (incl. (1): one RT8 record on the GPU,
labelled a D-054 clarification but changing an expected value), D-128, D-143 (2)-(4), D-144, D-151, and the
conductor's D-145..D-149, D-152, D-154, D-155.

## Proposed next steps and questions for the human
1. Approve the Phase 4 gate as PASS-WITH-ISSUES; then the conductor tags gate-P4 at the commit carrying this report.
2. Ratify the decisions listed above, or name the ones to revisit (D-120 (1) in particular).
3. I3-1: accept the stock row-group change (recommended) and record it.
4. I2-1: approve pinning numba-cuda ==0.30.4 / cuda-core ==1.2.2 in pixi.toml (recommended).
5. Disk: the WF3 uv cache (/home/danliba/parcels-wyatt-env/.cache) can be removed (~several GB) — your call; nothing
   deleted.
6. Cleanup: merged worktrees of Phase 4 and their branches (git branch -d, merged only), and two leftover conductor
   polling shells — on your go-ahead.
7. Approve starting Phase 5 PLAN with the design input list and the audit carry-overs.
