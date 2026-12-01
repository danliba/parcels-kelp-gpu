# P4-A Phase 4 audit (two sessions: P4-AUD1 items 1-5, P4-AUD2 items 6-10) — gate-auditor

Goal: an independent audit of Phase 4 (ORCHESTRA.md section 8 "Audit report") at the Phase 4 head named in the spawn
prompt. Write it to /home/danliba/parcels-gpu/orchestra/reports/P4-AUDIT.md.
- Code and test head for the gates: 5d05285c (gates P4a / P4 ran there). After it: orchestra/ commits, plus ONE bench/
  change (merge 06aa7879, P4-W2: the wyatt_gpu benchmark contender). Check with
  `git diff --stat 5d05285c..HEAD -- src tests bench tools orchestra/contracts orchestra/bin`.
- Verdict (session 2 only): PASS / PASS-WITH-ISSUES / FAIL.
- Each issue: blocker / major / minor, with evidence (file:line or a results id).
- P4a (G0.1b, G0.6b, G0.1c, G2.1b, G2.3b, G3.1a, G3.3a) is audited with Phase 4.

TURN DISCIPLINE:
- Session 1 writes P4-AUDIT.md in its first 3 turns with the full checklist skeleton, "in progress" per item.
- Every session Writes the whole file again after each item.
- Session 2 reads the file first and keeps items 1-5 as written (it may add cross-references, not rewrite them).
- Prefer one read-only script that checks several things. Keep the last 4 turns for the item summary (session 1) or
  the verdict (session 2).

Inputs (only these; no conversation):
- Phase diff: `git diff gate-P3..HEAD`.
  - code: src/parcels/gpu/{cuda,device,rng}/, src/parcels/kelp/{io,run}/, src/parcels/kelp/, src/parcels/_core/, bench/;
  - oracle: oracle/ (Phase 4 fixtures F-C, F-R);
  - tests: tests/check.py, tests/contract/{conftest.py, gpu/, kelpstep/, runloop/, harness/, expected_ids/}.
- Contract: orchestra/contracts/{MERGE_SPEC.md (v1.46-v1.66 and later edits), tolerances.yaml, gates.yaml};
  `git diff gate-P3..HEAD -- orchestra/contracts` for every change.
- orchestra/DECISIONS.md D-095..D-155 and OPEN-49..OPEN-84. orchestra/RISKS.md.
- Task reports orchestra/reports/P4-*.md (P4-AUDIT.md excepted).
- Results: ~/.orchestra-results/{harness,data,mesh,conversion,wfield,kelpstep,runloop,output,gpu}/ and attempts.jsonl;
  gate files gates-P4a-5d05285c61.json, gates-P4-5d05285c61.json. Gate evidence: gpu seq 75, harness seq 76, kelpstep
  seq 77, runloop seq 78 (all at 5d05285c); VERIFY data / mesh / conversion / wfield / output seq 79-83 (orchestra-only
  heads 3bde7c93, 0c59797b, f611bd06).
- Perf (report gates G4.6 / G4.7): orchestra/perf/P4-G4.6-bench-case1.md/.json, orchestra/perf/P4-G4.6/*.json,
  orchestra/perf/P4-G4.6-benchmark.png, orchestra/perf/P4-G4.7-stress.md/.json, orchestra/perf/P0-G0.3-cpu-baselines.md.
- Manifests: tests/MANIFEST.sha256, tests/golden/MANIFEST.sha256, orchestra/bin/INFRA.sha256.
- Fixtures: ~/data/golden/p4/*/PROVENANCE.json (and the p2 / p3 fixtures the gpu tests reuse).
- pixi.toml / pixi.lock (numba-cuda, cuda-core versions).

Checklist, session 1 (P4-AUD1):

1. Device numerics against the contract:
   - math mode: FK9 / FK10 / FK11 (no fma / contraction / fastmath / float32 in the step; the libdevice symbol set,
     incl. __nv_fabs added by D-148 / OPEN-83, and the OPEN-82 regex widening);
   - FK4 in-kernel time blend: after OPEN-84 (a) (D-149/D-150) the test compares device_step against the GPU's own
     kelp_rk4_step on the CPU-blended field, tolerance 0. Does the gate set as a whole still prove FK4 and the GPU-vs-CPU
     agreement (per_step, trajectory)?
   - G4.1: 8,998 / 9,000 bit-identical, h max 3.95e-10 m at day 10 (cos last-digit difference): consistent with
     tolerances.yaml P4.G4.1 and its stated reason?
   - RNG RG1-RG7; W on the device (B2b / B2d: FILE upload in float64); bytes per slot DS7, plan / ledger RT1-RT9, AS1-AS6.
   - The JIT key "_kelp_step_kernel:run_path_f32" (bench JSONs): what is float32 in the run path, and is it allowed?
2. CUDA context lifecycle repairs (parcels.gpu.cuda._context: ensure_live_context, live_kernel, install_reset_hook;
   P4-I1c, P4-B2c2, P4-B2c3):
   - what numba-cuda / cuda-core internals do they touch, and how would they fail on another numba-cuda version
     (pixi.toml pin vs lockfile)?
   - can they hide a real device error (e.g. swallow CUDA_ERROR_* or re-run silently)?
   - is the in-process gpu suite now order-independent (seq 63 chain reaction, seq 65/66 segfaults)?
3. Run path, I/O and integration: device run API, CPU <-> GPU resume (CR, RR rows), restart / rerun bit identity, O1
   (one row group per write, P4-B3b), GS1 (OPEN-81: even ids deleted at 12 h), the G4.4 ledger = plan, G4.5 launch time
   and JIT. Stock Parcels path unchanged (src/parcels/_core diff)?
4. FROZEN-TEST CHANGES since the Phase 4 test freeze be7ad1e5 (P4-T4e). Work this out independently:
   - `git log --format='%h %s' be7ad1e5..HEAD -- tests/` and `git diff be7ad1e5 HEAD -- tests/`;
   - for EVERY change: before / after, the reason (DECISIONS entry), and STRICTER / EQUIVALENT / LOOSER against the
     contract rows the test cites; what plausible wrong implementation would now pass that failed before;
   - in particular: OPEN-75 (FK11 (4) fastmath self-test now detects __nv_fast_cosf), OPEN-76 (hd3), OPEN-78 (g44_soa
     _free), OPEN-79 (fk4_2 fixture), OPEN-81 (GS1), OPEN-82 (regex), OPEN-83 (__nv_fabs), OPEN-84 (FK4 comparison
     target), D-128 (stale tests), the hand-edited MANIFEST lines of ff7a3e38 (P4-T5c);
   - state explicitly whether any change loosened a check. A loosening without an approved contract change is at least major.
5. Tests can fail and exercise their claims: the stub-failure records (P4-T4b..T4e reports and results); do the gpu
   tests check what tolerances.yaml P4 / P4a say; any test that would pass with a plausible wrong implementation
   (e.g. a device step that silently falls back to the CPU, a ledger that is computed from the plan rather than measured,
   a clock scan that misses bench/)?

Checklist, session 2 (P4-AUD2):

6. Manifests and edit history: `python3 -I orchestra/bin/verify_manifests.py check`; every contract change and
   re-freeze since gate-P3 traced to an approved decision; D-054 clarifications (e.g. D-143 GS1 wording, D-144 FK10)
   pure or not; no tolerance number or gate changed outside approved decisions; the human's orchestra/bin/run change
   0f79d9b6 (OPEN-80, NUMBA_CACHE_DIR) and its INFRA hash.
7. Gate evidence: can `check.py gates P4` / `gates P4a` pass on stale, partial, dirty or other-data evidence? Are seq
   75-78 at the clean 5d05285c, no overrides, all expected ids? The bench/ change after the gate (06aa7879): does it
   touch anything a gate reads (G4.5 clock_scan scans bench/**; harness seq 85 at 40a911ab passed 72/72; the clock scan
   file passed in the P4-W2 worktree)? Is a gpu re-run needed?
8. Report gates G4.6 / G4.7 against tolerances.yaml P4.G4.6 / P4.G4.7 report_contents and MERGE_SPEC BR1-BR6, AS6:
   - completeness (fields missing: BH6 dry plans, SB1 per-step host time, model IDs — see P4-P1's report);
   - the clock mix (perf_counter vs G0.3 time.time, N9-2);
   - bench case 1 releases N particles round-robin on 30 points with no diffusion (30 distinct trajectories at every N):
     what this means for the GPU numbers and the G4.7 output size vs the AS6 estimate, and the severity;
   - the Wyatt Sieminski section (comparison only, WF3 / BR2): stated as not gated and not like for like?
9. Float64 leaks, GPU-only and long-horizon behaviour: float32 anywhere in the device path; VRAM headroom (2M, 10M
   at 108 B / particle on 6 GB); WSL2 / driver specifics; what would only fail on real data, over long horizons
   (Phase 5 soak) or on another GPU. Write notes for Phase 5.
10. Process deviations, judged not fixed: the unattended run (D-132) and its merges; agents that hit turn limits and
    reports reconstructed or handed back early (P4-B2c, P4-B2c2, P4-P1); P4-B2d's merge held for a re-freeze;
    hand-edited manifest lines (P4-T5c); the Co-Authored-By trailers in conductor merge commits gate-P3..HEAD contrary
    to CLAUDE.md (noted in D-155); the WF3 environment outside the repo running third-party code (D-153); the
    perf-runner's driver script outside the repo (P4-P1b).

Rules:
- Write only orchestra/reports/P4-AUDIT.md, as a whole-file Write each time.
- Bash is read-only otherwise. Running `orchestra/bin/run python tests/check.py suite ...` is allowed (it writes results
  only); the gpu suite needs the gpu lock and `--gpu`, and runloop / kelpstep are heavy: prefer existing results.
- Do not commit.

Final message:
- session 1: item summaries and the issues so far;
- session 2: the verdict, and the full issue list with severities.

Cost is recorded by the conductor from the agent's returned usage, not self-reported.
