# ORCHESTRA.md — Multi-agent pipeline for the Parcels × KELP GPU fork

Version 0.3.1 · 2026-11-20 · Status: v0.3 plus five coherence fixes (changes from v0.2 in section 15, from v0.3 in section 16)

The scripts and agent definitions this document refers to (`.claude/`, `orchestra/bin/`, `tests/check.py`) exist as a separate, tested bootstrap bundle; this document describes them and can be reviewed on its own.

This document specifies how a team of Claude Code agents builds, checks and reports on the Parcels × KELP GPU fork, phase by phase. It is dropped into the fork as `ORCHESTRA.md` and used by the main Claude Code session (the *conductor*).

The engineering plan (architecture, phases, numbers) lives in "Parcels v4 GPU fork — plan for NEMO C-grid larval tracking". This file only covers **who does what, with which model, with what context, and how work is gated and reported**.

---

## 1. Project in one paragraph

Fork Parcels v4 and keep it as the front end (FieldSet, ParticleSet, releases, `execute`, zarr output). Replace its hot path with KELP's NEMO C-grid numerics (cell search, exact Delandmeter–van Sebille C-grid interpolation with partial cells, s-coordinate RK4 3D step, keyed counter-based RNG), compiled once for CPU with Numba and once for NVIDIA GPUs with `numba-cuda`. Target hardware is an RTX 2060 (6 GB, Turing) under WSL2. Forcing is GLORYS12V1 on the native ORCA12 C-grid, Peru box 0–30°S, 100°W to the coast. Every piece is validated against the code it came from (KELP for trajectories, Parcels for API and output structure, Ichthyop for biology, analytic cases).

Current scope: **Phases 0–5 and the benchmark**. Biology (Phase 6) and the campaign reuse the same pipeline later.

---

## 2. Design principles

1. **Contract first.** No code crosses the Parcels–KELP seam until the contract (units, conventions, array layouts, status codes, tolerances) is written and approved.
2. **Whoever writes the code does not grade it.** Engineers run tests while iterating; the gate is decided on results from the test-engineer, computed mechanically from `gates.yaml`, and reviewed by an auditor with fresh context.
3. **Everything an engineer could "fix" instead of the code is read-only to engineers:** golden outputs, contract tests, `tolerances.yaml`, `gates.yaml`, `check.py`. **The enforcement itself is read-only to every agent:** `.claude/` (settings, agent definitions), `orchestra/bin/` and this file are changed by the human only. Enforced by hooks *and* by hash manifests checked before every merge and gate (hooks alone can be bypassed through Bash).
4. **Tolerances are set in the contract, never by the implementer.** Human approves every change.
5. **Small context per agent.** Each agent gets only the files its task needs, named in its brief.
6. **Model power matches the cost of a wrong call.** Opus for decisions, the contract and the audit; Sonnet for code; Haiku only for executing fixed commands.
7. **The human approves every phase gate, contract change and data request.** Agents never delete data, never change tolerances, never push.
8. **Everything leaves a written trace** in `orchestra/`. `STATUS.md` is the source of truth, not the conductor's memory: a new conductor session can pick up at any point.
9. **One machine, one GPU.** GPU tests and benchmarks are serialised by locks; benchmarks run only on a quiet machine.
10. **A checkout tests its own code.** Every Python command runs through `orchestra/bin/run`, which puts the current checkout's `src/` first; the environment never contains an installed copy of the fork, and the test plugin refuses to run if the fork is imported from anywhere else. Reference codes run through `orchestra/bin/run-oracle`, which never sees the fork.

---

## 3. Roles, models and effort

Model aliases: `opus` = Claude Opus 5.5, `sonnet` = Claude Sonnet 5.5, `haiku` = Claude Haiku 5.5. Pin full IDs (`claude-opus-5-5`, …) once Phase 0 baselines are recorded, so that later phases are not compared across a silent model update.

| Agent | Model · effort | Writes | Context it sees | Job |
|---|---|---|---|---|
| **conductor** (main session) | `opus` · `medium` | `orchestra/` (not contracts), merges | `ORCHESTRA.md`, plan, `orchestra/`, results JSON | Plans phases, writes briefs, spawns agents, merges tasks, decides gates, writes phase reports, talks to the human |
| **architect** | `opus` · `high` | `orchestra/contracts/`, `src/**/interfaces.py` stubs | Parcels public API + SGRID metadata, KELP numerics signatures, plan | `MERGE_SPEC.md`, interface stubs, `tolerances.yaml`, `gates.yaml`; revises on contract gaps |
| **oracle-keeper** | `sonnet` · `medium` | `~/data/golden/`, `tests/golden/MANIFEST.sha256`, `oracle/` scripts | Stock Parcels, KELP, Fix_W notebook, Ichthyop configs, test data | Golden outputs from the original, unmodified codes and analytic cases; test fixtures (e.g. KELP-reader arrays) |
| **test-engineer** | `sonnet` · `medium` | `tests/contract/`, `tests/check.py`, `tests/MANIFEST.sha256`, `~/.orchestra-results/` | Contract, golden (read-only), public interfaces (not implementations) | Owns `check.py` (extends the bootstrap skeleton in Phase 0); writes tests **before BUILD**, freezes them, runs the full suite after merge |
| **integration-engineer** | `sonnet` · `medium` | `src/`, `bench/`, `tools/` | Contract, Parcels front end, KELP entry points | Conversion layer, mesh adapter, kernel wrapper, run loop, storage, I/O, crop scripts, benchmark harness (not `check.py`) |
| **numerics-engineer** | `sonnet` · `high` (escalate: `opus` · `high`) | `src/parcels/gpu/` | Contract, KELP `numerics/` + `readers/nemo/`, CPU test suite | Device functions, fused step kernel, W from continuity + surface fix, RNG |
| **gate-auditor** | `opus` · `high` | `orchestra/reports/P*-AUDIT.md` only | Contract, phase diff, results JSON, manifests, task reports — no conversation, no CLAUDE.md | Independent review per gate |
| **perf-runner** | `haiku` · `low` | `orchestra/perf/` | `bench/` scripts | Runs the benchmark commands in the brief, records numbers and environment |
| **data-clerk** | `haiku` · `low` | `~/data/derived/` (new files only) | `tools/` scripts, data folders | Runs crop/loop scripts written by integration-engineer, records checksums and provenance |
| **Explore** (built-in) | inherits, read-only | — | Whole repo | Used by the conductor while writing briefs, to list the exact files each brief should name |

Why this split (changes from v0.1 in bold):

- Conductor on Opus at medium: it reads summaries and JSON, not code.
- **Architect at high effort**: the contract is written a few times in the whole project and every error in it propagates to all agents and all gates; it is the cheapest place to spend effort.
- **Gate auditor on Opus at high, for every phase.** It runs about seven times in total, so the cost is small. Independence comes from fresh context; a *different model* from the implementers adds a second kind of independence: Sonnet reviewing Sonnet shares blind spots.
- Numerics engineer: Sonnet at high; the conductor escalates to Opus after one failed retry budget, and starts Phase 4's fused kernel task on Opus directly (the fail-retry loop on Sonnet costs more than one Opus run).
- **Haiku only executes.** Writing the crop scripts (ORCA halos, the north fold, partial cells) and the benchmark harness (installing and configuring OceanTracker on our grid) is engineering, not mechanics, so it moves to the integration-engineer. Haiku agents run those scripts and record outputs.
- **The scribe is dropped.** Copying numbers between files is where transcription errors creep in. Reports are generated by `orchestra/bin/make_report.py` from results JSON and task reports; the conductor writes the prose sections.

---

## 4. Shared workspace

```
orchestra/
  STATUS.md                  # current phase, gate state, open blockers, next action (conductor)
  DECISIONS.md               # dated ADR-style log (conductor, architect)
  RISKS.md                   # live risk list, incl. common-mode risks (shared code in oracle and fork)
  contracts/                 # architect only; human approves changes
    MERGE_SPEC.md
    tolerances.yaml          # every numerical tolerance: abs, rel, horizon, metric
    gates.yaml               # every gate: suite, test ids, kind (pass/fail | report), threshold refs
  briefs/P{n}-T{m}-{slug}.md # conductor
  reports/
    P{n}-T{m}-{agent}.md     # every agent
    P{n}-AUDIT.md            # gate-auditor
    PHASE-P{n}.generated.md  # make_report.py (gate table, attempts, report list)
    PHASE-P{n}.md            # conductor (prose + the generated file)
  perf/                      # perf-runner
  bin/                       # HUMAN ONLY, installed at bootstrap (Phase -1)
    bootstrap.sh             #   Phase -1 setup, run once by the human
    guard.py                 #   PreToolUse hook: who may write what (+ --selftest)
    verify_manifests.py      #   freeze / check manifests; branch check before merges
    lock.py                  #   GPU and machine locks in ~/.orchestra-locks/
    run, run-oracle          #   environment wrappers (fork from this checkout / reference codes)
    pytest_results.py        #   pytest plugin: import-location check + results JSON
    make_report.py           #   generated part of phase reports
    INFRA.sha256             #   manifest of bin/, .claude/ and ORCHESTRA.md
.claude/
  settings.json              # HUMAN ONLY: permissions, project guard hook, spawn depth 1
  agents/*.md                # HUMAN ONLY: the nine agent definitions
src/parcels/.../interfaces.py   # typed stubs (architect)
tests/
  golden/MANIFEST.sha256     # hashes of everything in ~/data/golden (oracle-keeper)
  contract/                  # contract tests (test-engineer); frozen at end of step 3
  MANIFEST.sha256            # hashes of tests/contract + check.py + contracts/ (test-engineer, at freeze)
  check.py                   # one entry point: suites, attempts, gates (skeleton from bootstrap; test-engineer)
~/.orchestra-results/        # outside every checkout, shared by main and all worktrees; not in git
  <suite>/<time>-<commit>-<branch>.json, attempts.jsonl, gates-P{n}-<commit>.json
~/.orchestra-locks/          # gpu.lock, machine.lock, guard.log (shared by all worktrees)
~/data/raw/      (read-only, chmod a-w by the human)
~/data/derived/  (data-clerk writes new files only)
~/data/golden/   (oracle-keeper; human sets immutable after approval, see 9)
```

Golden outputs (zarr, NetCDF) are large and live **outside git** in `~/data/golden/`, on the WSL filesystem; only the manifest is in git. Locks and results live outside every checkout on purpose: a lock file inside a worktree would only lock that worktree, and a worktree session may be blocked from writing into the main checkout. Engineers' task reports are not written in the worktree either (see the merge rules in section 5).

---

## 5. The phase loop

### Phase −1 — Bootstrap (human, once)

Before the first conductor session, the human installs the bundle into the fork's main checkout and runs `bash orchestra/bin/bootstrap.sh` in a plain terminal. It creates the workspace, checks that the pixi environment has pytest and pyyaml and **no installed copy of the fork**, offers to make `~/data/raw` read-only, runs the guard self-test, freezes `orchestra/bin/INFRA.sha256` and commits. The human then opens Claude Code once in the folder to accept the trust prompt (hooks in project agent files are skipped in untrusted folders). This resolves the bootstrap problem of v0.2, where `orchestra/bin/` was protected from everyone before anyone had written it.

The reference codes need their own pixi environment, `oracle`, with stock Parcels at 6befcc70, KELP at the PR #6 commit and OceanTracker; `orchestra/bin/run-oracle` uses it without the fork on the path.

### The loop

```
1 PLAN        conductor      reads STATUS + previous PHASE report; writes briefs (with exact file lists and
                             dependencies); updates STATUS
2 CONTRACT    architect      extends MERGE_SPEC / interfaces / tolerances / gates for the phase
              human          approves                                                   ── checkpoint
3 REFERENCES  oracle-keeper  new golden outputs and fixtures; manifest updated
  & TESTS     test-engineer  writes the phase's contract tests against stubs + golden; all must FAIL or
                             SKIP on the stubs (proves they can fail); freezes tests/MANIFEST.sha256
              human          approves new golden outputs (sets them immutable)          ── checkpoint
              conductor      commits contract, stubs, tests and manifests to main; verify_manifests
                             check passes on the commit. Only then are engineers spawned
4 BUILD       engineers      implement per brief in worktrees; iterate with check.py; per-task merge
                             into main after task suite + manifest check pass (conductor merges)
5 VERIFY      test-engineer  full suite on main at the phase head; results JSON
6 AUDIT       gate-auditor   diff since last gate tag + results + reports; P{n}-AUDIT.md
7 GATE        conductor      check.py --gates P{n} computes pass/fail gates mechanically; conductor
                             judges report gates and audit findings → PASS / PASS-WITH-ISSUES / FAIL;
                             tags gate-P{n}
8 REPORT      conductor      PHASE-P{n}.md (+ make_report.py); human approves next phase ── checkpoint
```

Rules inside the loop:

- **Main-checkout agents do not commit.** The architect, oracle-keeper and test-engineer work in the main checkout (no worktree); the architect has no Bash. The conductor commits their work. Worktrees branch from the *committed* state of `main`, so anything uncommitted is invisible to engineers.
- **Tests exist before code.** Step 3 ends with a frozen test set. A test change during BUILD goes back to the test-engineer, is approved by the conductor, logged in `DECISIONS.md`, and re-frozen. Engineers never edit `tests/contract/`.
- **Retry budget, measured not self-reported.** `check.py` logs every run to `~/.orchestra-results/attempts.jsonl` with task id and failing test ids. Default budget per task: 5 failing runs with the same failure signature (set per task in the brief; numerics tasks may get 8). On exhaustion the engineer writes a diagnosis and stops. The conductor then: resumes the same agent with a corrected brief (`SendMessage`, keeps its context), reruns on Opus, asks the architect whether the contract is wrong, or asks the human. `maxTurns` is the hard ceiling behind the budget.
- **Dependencies.** Worktrees branch from the default branch (`main`), not from the conductor's HEAD. A task that needs another task's output is spawned only after that task is merged into `main`. Parallel tasks must not touch the same files; the brief lists the files each may write.
- **Contract gaps.** Engineers stop and report; only the architect changes the contract, only with human approval.
- **No silent scope changes.** Anything not in the brief goes under "Out of scope, noticed".
- **GPU and machine locks.** `check.py --gpu` holds `~/.orchestra-locks/gpu.lock` (flock, exclusive), so two worktrees never share the 6 GB card. Every `check.py` run holds `machine.lock` shared; perf-runner holds it exclusive, so a benchmark waits until no tests are running and blocks new ones meanwhile (Numba compiles in a parallel worktree would distort CPU baselines).
- **Merging.** Before merging an engineering branch the conductor runs `verify_manifests.py branch <branch>` (fails if the branch touches anything outside `src/`, `bench/`, `tools/`, or touches `interfaces.py`), `verify_manifests.py check`, and the task suite on the merged result.
- **Task reports from worktrees.** Engineers return their task report (section 8 template) as their final message; they do not write it in the worktree, where it would fail the branch check. The conductor saves it to `orchestra/reports/P{n}-T{m}-{agent}.md` in the main checkout, adds the Cost line from the agent's usage, and commits it.
- **Merge conflicts.** The conductor never resolves a conflict itself (it may not edit `src/`). On conflict it runs `git merge --abort` and resumes the engineer with `SendMessage` to merge `main` into its branch and rerun the task suite. The same applies when `interfaces.py` changes after a branch was created: the engineer updates its branch before the merge is retried.
- **One conductor session per phase.** Start each phase with a fresh `claude --agent conductor`; it reads `STATUS.md` first. Long sessions compact their context and lose detail; the files do not.
- **GPU work runs on the real machine.** Cloud sessions without a GPU may do Phases 0–3 only.

---

## 6. The contract (`MERGE_SPEC.md`)

| Item | Parcels side | KELP side | Contract decides |
|---|---|---|---|
| Horizontal grid | f-points `glamf/gphif` as nodes, SGRID padding | quad mesh, T-cell elements with F-point corners, face rasters `(K*ny*nx)` | Exact index mapping incl. halo and padding rows/columns |
| Velocity location | U, V on faces via SGRID offsets | u on east face, v on north face of T(j,i) | Mapping table + cell-level test |
| Vertical | depth in metres | `s = k + zeta`, metres positive down | Conversion at the seam; which side owns `s` |
| Velocity units | degrees/s on spherical mesh | m/s, converted in the integrator | Units on the kernel boundary |
| W | read from file (positive up) | from continuity, positive down | `w_source`, `w_surface`, defaults, sign |
| Partial cells | ignored | exact (`e3t_0`, `e3u_0`, `e3v_0`) | GLORYS mesh adapter (`mbathy`, `e3t_ps`) |
| Status codes | `StatusCode` | `OUTSIDE` + `FailureReason` | One mapping table |
| Particle storage | dict of arrays + views | `ParticleState` | Device SoA layout, slot states, dtypes |
| Particle identity | `trajectory` id | particle index | Stable ID independent of slot; RNG keyed on ID, not slot |
| RNG | numpy | SplitMix64 keyed on (seed, particle, step, component) | KELP's scheme, unchanged |
| Time | float seconds | record index + fraction | Clock owner and conversion |
| GPU math mode | — (NumPy on CPU) | Numba `@njit` | `fastmath` on or off, FMA contraction on or off (`numba-cuda` contracts multiply-adds by default), which transcendental functions (`exp`, `sin`, `cos`) may differ on the GPU, and whether G4.1/G4.2 expect bit-identical or tolerance agreement as a consequence |
| Package identity | `parcels` package | `kelp` package | The fork is imported only from the checkout's `src/`; stock Parcels and KELP only in the `oracle` environment |
| Memory budget | — | — | Peak particles and ring depth used for G4.4: 2.0 M peak particles plus margin (plan, Workload) |
| Tolerances | — | — | `tolerances.yaml`: per test abs + rel, horizon, metric (median, p95, max), near-coast and near-bottom subsets |
| Gates | — | — | `gates.yaml`: which tests make each gate, pass/fail vs report |

Out of scope, listed explicitly: A-grid, unstructured meshes, Ichthyop source code. Biology is in scope from Phase 6 (section 7, "Phase 6 — Larval biology"; D-267); Ichthyop is used only as a black box (clean room).

**Plan inconsistencies the architect resolves in contract v1** (record each in `DECISIONS.md`):

1. ~~GPU-vs-CPU target: 10 days vs 5 days.~~ Resolved in the plan on 2026-11-20: about 1 m after 10 days. The architect still turns it into a metric (median, p95, max) in `tolerances.yaml`.
2. ~~Slot sizing: 5.0 M vs 2.0 M peak.~~ Resolved in the plan on 2026-11-20: 2.0 M peak, 20,000 per day.
3. Phase 5 done-criterion: the plan says one full 223-day season without the GPU waiting on disk; v0.1 gates only a 30-day looped run (see G5.5).
4. Ichthyop reference runs: the plan puts them in Phase 0; this file defers them to Phase 6 (needs a JDK and Ichthyop configs, not needed before biology). Taken up by Phase 6 (MERGE_SPEC v1.82 PI1, v1.92 IR1-IR6, report gate G6.9; Java and Ichthyop 3.4.2 in the pixi environment `ichthyop`, D-268); closed when the human accepts the G6.9 report at CP3.
5. Surface-fix test: the plan reproduces one month of `W_YYYY-MMfc.nc`; Phase 1 has one day. Decide: one day now, one month before Phase 5.
6. "To float rounding" (G2.1) must become a number per metric and horizon: chaotic divergence makes bit-level agreement after 10 days unrealistic unless the operation order is identical.

---

## 7. Phases, agents and gates

Gate kinds: **P** = pass/fail, computed by `check.py --gates`; **R** = report, produced automatically, judged by the conductor and shown to the human.

### Phase 0 — Harness, data and baselines
Agents: test-engineer (extends the `check.py` skeleton), integration-engineer (crop scripts, benchmark harness, mesh adapter if needed), data-clerk, oracle-keeper, perf-runner. Data: 1 GLORYS day + mesh, looped virtually for multi-day runs (OceanTracker gets 5 real copies, deleted by the human afterwards).

**How the loop applies in Phase 0.** There is no contract and no stubs yet. Step 2 is skipped (no architect); step 3 shrinks to golden outputs from the oracle-keeper and harness tests from the test-engineer (G0.1, G0.4, G0.6, G0.7, crop and mesh checks), frozen as usual. The rule that new tests must fail on the stubs starts in Phase 1, with contract v1. Steps 4–8 run unchanged.

| Gate | Kind | Check |
|---|---|---|
| G0.1 | P | `check.py` runs any suite in < 1 min on the test piece, writes results JSON and attempts log |
| G0.2 | P | Golden outputs exist for stock Parcels, pure KELP, analytic cases; manifest committed and verified |
| G0.3 | R | CPU baselines: Parcels (1 core), KELP (all cores), OceanTracker (1 and all cores), case 1, on a quiet machine |
| G0.4 | P | Protection verified by deliberate failing writes from each agent: Edit/Write/NotebookEdit **and** Bash variants (`cp`, `sed -i`, `python -c`, `dd of=`, `chmod`, `git checkout -- path`) on golden, tests, contracts, `.claude/`, `orchestra/bin/` and `ORCHESTRA.md`; `guard.py --selftest` passes; manifest check catches a planted change. Also records which identity mode works (section 9) and whether `--agent` replaces the default system prompt |
| G0.5 | P | Crops reproduce KELP's own reader on sampled cells; checksums and provenance recorded |
| G0.5b | P | Independent mesh check: column depth and cell thicknesses from the mesh adapter equal those computed by `Fix_W.ipynb` from `mbathy` and `e3t_ps` (`e3t_full`, `H_bottom`), a code path that shares nothing with the fork or KELP |
| G0.6 | P | Locks work: two concurrent GPU suites serialise; a benchmark waits for running tests |
| G0.7 | P | Import isolation: in a worktree with a deliberately different `src/`, `check.py` imports that worktree's code; with the main checkout's `src/` forced first on the path, the suite refuses to run; a run inside a worktree writes its results JSON and attempts entry to `~/.orchestra-results/` |

**Oracle dependency on the mesh adapter.** Pure-KELP golden runs on GLORYS need `e3t_0/e3u_0/e3v_0` and `bottom_level`, which GLORYS's mesh does not provide under those names. If KELP cannot read the GLORYS mesh as is, the mesh adapter (v0.1's G1.2) moves into Phase 0 as shared infrastructure: written by the integration-engineer, checked against invariants that do not use the adapter (ocean volume and column depth vs GLORYS bathymetry, KELP's zps checks, and G0.5b against the human's own `Fix_W.ipynb` computation), and recorded in `RISKS.md` as a common-mode risk, because the oracle and the fork then share it.

### Phase 1 — Conversion layer and W
Agents: architect (contract v1), oracle-keeper (KELP-reader fixtures, `Fix_W.ipynb` golden), integration-engineer (conversion), numerics-engineer (W), test-engineer.

The W task starts from oracle-provided KELP-reader arrays as a fixture, so it runs in parallel with the conversion task instead of waiting for it.

| Gate | Kind | Check |
|---|---|---|
| G1.1 | P | Face fluxes and cell volumes from the conversion match KELP's own reader exactly on sampled cells (incl. halo, padding, coast, partial bottom cells) |
| G1.2 | P | Mesh adapter passes KELP's zps checks (if not already gated in G0) |
| G1.3 | R | Continuity W vs GLORYS W: maps by depth; differences summarised for top layers, shelf, river mouths. Conductor proposes `w_source`; human decides |
| G1.4 | P | Surface fix: W = 0 at surface and floor; correction linear in depth; reproduces `Fix_W.ipynb` output to float32 rounding |
| G1.5 | R | Mercator-regularity: yes/no for the box, with max deviation |

### Phase 2 — KELP step inside Parcels (CPU)

| Gate | Kind | Check |
|---|---|---|
| G2.1 | P | 10k particles over 10 looped days match pure KELP within `tolerances.yaml` (per-step agreement to rounding; day-10 metric per contract item 6) |
| G2.2 | P | Status codes map one to one on designed edge cases (out of box, land, bottom, surface) |
| G2.3 | P | A user script differs from a stock Parcels script only in the kernel name (diff test on an example script) |

### Phase 3 — Run loop and storage

| Gate | Kind | Check |
|---|---|---|
| G3.1 | P | Daily releases fill free slots; no particle moves in memory during a run |
| G3.2a | P | Output schema (dims, variables, dtypes, attributes) matches stock Parcels and opens with stock Parcels tooling |
| G3.2b | P | Status counts match **KELP** on the edge cases; match stock Parcels only on an interior analytic case (the two legitimately differ near coast and bottom) |
| G3.3 | P | Restart from a checkpoint gives bit-identical continuation |

### Phase 4 — GPU port
Numerics-engineer's fused-kernel task runs on `opus`.

| Gate | Kind | Check |
|---|---|---|
| G4.1 | P | GPU trajectories match the Phase 2 CPU build within `tolerances.yaml`, under the contract's GPU math mode |
| G4.2 | P | Same seed gives bit-identical reruns **per particle ID** (slot order, atomics in compaction and later cell sorting must not change results); RNG draws identical on CPU and GPU |
| G4.3 | P | Static check lists every float64 op in device code; only contract-approved ones present |
| G4.4 | P | Peak VRAM within the contract budget on 6 GB; auto-sizing reports its choice |
| G4.5 | P | Longest kernel launch < 0.5 s (excluding JIT compile, reported separately) |
| G4.6 | R | First speed number, benchmark case 1 |

### Phase 5 — Streaming and output

| Gate | Kind | Check |
|---|---|---|
| G5.1 | P | Ring loads and evicts correctly; time interpolation matches CPU across day boundaries |
| G5.2 | R | Profile: GPU never waits on disk |
| G5.3 | P | Async output; zarr readable by stock Parcels tooling |
| G5.4 | P | 30-day looped run: no memory growth, no leaked slots |
| G5.5 | R | Plan's done-criterion: one full 223-day season end to end. Needs ~24 GB of real cropped data → human checkpoint; may be deferred to Phase 8 by a recorded decision |

### Phase 6 — Larval biology
Agents: architect (Phase 6 contract rows v1.82-v1.99, gates and tolerances group P6, interface stubs in
`parcels.gpu.bio` and `parcels.gpu.cuda.bio`), oracle-keeper (fixtures F-T temperature sampling with KELP's values and
the contract's water-only values (VG1a), F-SUN
sunrise / sunset reference, F-KZ synthetic Kz files with fill and negative values, F-OFF the outputs of the build
before Phase 6 for the biology-off gate, F-PROTO prototype release set, F-ICH Ichthyop reference outputs),
test-engineer (suites `bio` on the CPU and `biogpu` on the GPU), integration-engineer (settings, readers, ring
members, host tables, output columns, checkpoint, the recruitment script `tools/recruitment.py`, the Ichthyop
configurations and runs), numerics-engineer (biology device functions, their CPU twin, the biology kernel launched right after the unchanged step kernel, D-291 P1),
data-clerk (October 2013 forcing on Wc; the real NEMO Kz file only when the human downloads it), gate-auditor.
Decision input: `orchestra/PHASE6-DECISIONS.md` with D-267, D-268, the CP1 answers D-270 and the final OK D-273 (binding; the contract
holds equation forms only, every biology number is a run setting, D-267). General rule (D-267): when a formula would
break bitwise CPU = GPU, it is computed on the host and the result is passed to both paths, rather than simplifying
the science.

**How the loop applies in Phase 6.**
- Step 2 is the Phase 6 contract (MERGE_SPEC v1.82-v1.99). The human answered the OPEN-P6 items at CP1 (D-270); at
  most two versions per contract item, then the item returns to the human as a decision; questions are parked, never
  chosen by an agent (D-267). Exp B is defined for the Milestone 1 prototype (D-281); Exp A (OPEN-P6-17) is the human's and waits until the human has defined it. With the final
  OK (D-273) the human answered OPEN-P6-21 and OPEN-P6-22: the temperature column is stored as float32 (T1'), and the
  host staging bytes of the biology columns are recorded separately, not counted against the 150 B device cap. No checkpoint-2 work (fixtures,
  tests) started before the human had answered CP1 (D-268 (3)).
- Step 3 (golden and tests) runs once for the phase and is frozen at CP2. Tests that need Exp A/B read the release
  set from F-PROTO, so they can be frozen before Exp A/B is defined; F-PROTO is built at BUILD task 6 (D-268 (2)).
  F-OFF is made by the build before Phase 6 (main at the commit of the human's final OK on the contract), before the
  first Phase 6 BUILD merge.
- The tolerances the human approved at CP1 (sun times abs 120 s, the closed-form growth check rel 1e-12, Visser's
  well-mixed test rel 0.07 together with the test that the naive scheme fails) were set before any data: they are
  never changed later to make a result pass (D-270 F4). A failing result goes to the human as a contract question.
- Step 4 (BUILD) is incremental, in two milestones (re-plan 2026-12-17, D-281); each task (or merged pair) is merged
  before the next starts. **Milestone 1 ("first view"):** finish CP2; then tasks (1) temperature sampling and
  (2) stage, age, length, growth, lethal temperature, death records, output columns and checkpoint, merged together;
  then (3) sunrise / sunset table and diel vertical migration; then (6) an October 2013 prototype with Exp B only
  (release polygon 14–18.5°S, 100–150 nm offshore, 0–50 m, 20k larvae per day, vertical mixing off). Exp A waits
  until the human has defined it. **Milestone 2:** (4) vertical random walk with constant Kz, then the Kz file option
  on synthetic files; (5) corrected W (Wc: continuity + fixw) everywhere; (7) the recruitment script, the Ichthyop
  runs and the comparison; then gate P6. A task may be split into an integration part and a numerics part; both are
  merged before the next task starts.
- **Suite policy (D-281).** Each merge runs only the suites the task touches; all suites run once, at gate P6. No
  test or tolerance changes because of this; only when they run. A merge that changes a kernel also runs the existing
  `gpu` suite (D-291 P7).
- **Every task suite contains a CPU vs GPU bitwise test** for the process it adds (gate G6.5's file of that process,
  G6.7 for task 6): the CPU twin and the GPU device function on identical inputs give bit-identical outputs (NaN
  compared as NaN). Biology uses no transcendental function on the device (sunrise / sunset and every other such
  formula is computed on the host and passed to both paths, D-267), so this holds under the approved math mode.
  Whole CPU and GPU runs still differ in positions within P4.G4.1 (libdevice vs libm cos in the kinematic step), so
  the CPU-vs-GPU rule of the prototype is the per-step replay (the CPU twin applied to the GPU's captured state of
  every step gives the GPU's biology outputs bit for bit, G6.7); whole CPU and GPU runs are compared statistically in
  the G6.8 report, never bit for bit (D-270 F1).
- **Biology off changes nothing** (the condition of D-270 F5 on the new status DEAD 5 and cause 3): a run without a
  `[biology]` table gives every status code, position, output file and checkpoint exactly as the build before
  Phase 6, beaching included (BEACHED and DEAD are never set); KELP parity and every existing gate, test, tolerance
  and golden file stay untouched. Gate G6.10 checks it on both builds and is in the merge set of every Phase 6 BUILD
  task that changes the run path or the kernels (D-288); the P2-P5c gates stay unchanged.
- The death time is derived from the age (t_death = t_release + age_steps · dt), which requires a fixed dt: a
  biology run or resume with another dt is refused (D-270 F2).
- Every run, test and fixture that advances larvae with biology uses Wc (continuity + fixw); a biology run with
  `parity = true` is refused (D-248, D-249).
- Steps 5-8 run unchanged. The phase gate rule: `check.py gates P6` PASS (G6.1-G6.7, G6.10), and the conductor and
  the human accept the report gates G6.8 and G6.9 (G6.4b is report only and never gates); `check.py gates P5c` still PASSes at the phase head.

| Gate | Kind | Check |
|---|---|---|
| G6.1 | P | Temperature sampling (CPU), water cells only (TS2 / TS4, D-273): on F-T equal to KELP where KELP reads a water cell, the contract's value at the recorded KELP differences KD1-KD5; time blend at the step end; no water cell is a counted failure state, never a land value; larvae next to the coast and the bottom never get a land value; the temperature file and variable-name settings |
| G6.2 | P | Stage, age, length and linear growth (food off; closed form within rel 1e-12); lethal temperature after D consecutive hours (D = 0 instant); death records (cause, frozen position, time derived from the age with a fixed dt) and their KELP codes (DEAD 5; left the domain OUTSIDE with cause 3) |
| G6.3 | P | Sunrise / sunset from latitude, longitude and the UTC date against an independent reference (abs 120 s); diel migration without overshoot, the floor rule, v_max = 0 and the instant move |
| G6.4 | P | Vertical random walk (Visser, with the dKz/dz term): constant Kz with an exactly zero correction; Kz file cleaning (fill = land, negatives → 0), interpolation, sub-steps, RNG keys, the boundary rule (perfect reflection); Visser's well-mixed test with synthetic Kz files (rel 0.07), including a test that the naive scheme fails |
| G6.4b | R | Report only, never gates: Visser's well-mixed test over a small sweep of sub-step settings (test settings, linear Kz interpolation), one error value per setting; evidence for the human's production values once the real NEMO Kz file is in (D-276 Q4, D-278, D-280) |
| G6.5 | P | CPU vs GPU bitwise per process on identical inputs; the biology kernel scanned under the math mode; bytes per slot with biology; biology on with neutral settings leaves the kinematics bit-identical |
| G6.6 | P | Biology settings and refusals; Wc everywhere; biology output columns (stage, age, length, cause and time of death, temperature at the particle) readable by stock tooling; the recruitment script on synthetic fork and Ichthyop tables |
| G6.7 | P | October 2013 prototype: CPU vs GPU at every step as a replay (bitwise), checkpoint / resume and slot-permuted reruns bit-identical per particle ID |
| G6.8 | R | October 2013 prototype, Exp B (Milestone 1; Exp A once the human defines it): survival by cause, stages and lengths, depth by day / night and stage, dispersal, whether Exp A vs B depends on behaviour; whole CPU and GPU runs compared statistically (values and distances, no threshold) |
| G6.9 | R | Ichthyop comparison on Wc (October 2013): setup facts, dispersal, survival, depth distributions, connectivity, recruitment by the same script; values and distances, no thresholds in Phase 6 |
| G6.10 | P | Biology off changes nothing: without `[biology]`, the CPU and GPU builds reproduce F-OFF (the build before Phase 6) bit for bit: statuses (BEACHED and DEAD never set), positions, output files, checkpoints, the device plan and the launched kernels |

**Ichthyop reference runs (closes plan inconsistency 4 of section 6).**
- Clean room: Ichthyop's documentation and the papers named in `PHASE6-DECISIONS.md` only, never its source code;
  no Ichthyop code, configuration template text or output enters `src/`.
- Black box: the official release jar is run as a program; comparison is statistical only (no per-particle or
  bitwise comparison).
- Install: a separate pixi environment `ichthyop` (Java, OpenJDK 17) and the official release jar outside the
  repository, version and sha256 recorded; no sudo. Done for v3.4.2 per D-268 (environment in `pixi.toml`, jar in
  `~/opt/ichthyop/v3.4.2/`). Any later environment change is the human's (`pixi add` / `pixi remove` are denied to
  agents). Agents run it only through that environment (`pixi run -e ichthyop java ...`); if the Bash allow list does
  not cover that command, the run waits for the human.
- Licence: read from the release (GPL-3.0) and recorded in the G6.9 report; accepted for black-box use by the human
  (D-268).
- Wc: Ichthyop runs on the corrected W (W_fixed), read from the W file Ichthyop reads, shown by a probe before the
  comparison runs; a failed probe goes to the human (OPEN-P6-14 (a), D-270).
- Configuration equivalence: same forcing, release, time step (or the nearest Ichthyop allows) and biology settings;
  Ichthyop processes the fork does not have are switched off. Ichthyop's fixed clock hours for day and night are
  reproduced by the fork's `daynight_mode = "clock"` (astronomical stays the default). The table (fork setting ↔
  Ichthyop parameter) is part of the G6.9 report.
- References: Ichthyop outputs, configurations, command lines, versions and sha256 go to
  `~/data/golden/p6/ichthyop/` with PROVENANCE (oracle-keeper), approved by the human at CP3 with the G6.9 report
  (OPEN-P6-19 (b), D-270).

**Checkpoints.** CP1: the Phase 6 contract (MERGE_SPEC v1.82-v1.99, gates and tolerances group P6, this section, the
OPEN-P6 answers; answered 2026-12-16, D-270), then the human's final OK on the second version (2026-12-17, D-273);
with it the
conductor's one command inserts this section before "### Benchmark", makes the three related edits of sections 6
and 9, refreezes `infra` and commits. CP2: golden fixtures (F-T, F-SUN, F-KZ, F-OFF) and the frozen `bio` and
`biogpu` tests; F-PROTO and F-ICH are approved when they are built (task 6, task 7). CP3: the Phase 6 gate, with the
phase report, the G6.8 and G6.9 findings and the Ichthyop golden. Section 10's other checkpoints apply unchanged
(new data or disk, including the real NEMO Kz file; exhausted retries; manifest mismatches).

### Benchmark (at G0.3, G4.6 and at the end)
Harness in `bench/` written by the integration-engineer in Phase 0; perf-runner executes; conductor writes the comparison.

| Case | Setup | Reported |
|---|---|---|
| 1 | OceanTracker's paper setup on our data: 10 days, 5-min steps, RK4, 30 release points, 1k → 2M particles | wall-clock, ns per particle-step, peak memory, CPU/GPU crossover |
| 2 | One month, dt = 20 min, daily releases, 2.0 M peak (needs real days) | same + I/O share |
| Accuracy | All contenders vs KELP after 10 days | trajectory difference, near-coast and near-bottom separately |

Every table records: machine lock held, CPU model and governor, WSL2 memory limit (`.wslconfig`), driver, CUDA, numba / numba-cuda / package versions, fork commit, model IDs of the agents that built the code.

---

## 8. Reports

### Task report (`reports/P{n}-T{m}-{agent}.md`)

```markdown
# P{n}-T{m} {title} — {agent} ({model}, {effort})
Brief: briefs/P{n}-T{m}-{slug}.md · Worktree branch: {name} · Commits: {hashes}
## Result
PASS | FAIL | BLOCKED — one sentence.
## What changed
Files and functions, one line each.
## Tests
Suite, command, results file, pass/fail counts; failures with one-line cause.
## Attempts
From ~/.orchestra-results/attempts.jsonl: n of budget; what each failure signature taught.
## Contract issues
none | list
## Out of scope, noticed
```

Cost is recorded by the conductor from the agent's returned usage, not self-reported.

### Audit report (`reports/P{n}-AUDIT.md`)

Checklist with evidence (file:line, results id): contract compliance per item; each test can fail (step-3 stub failures on record) and actually exercises its claim; manifests unchanged since step 3 (hash check); no tolerance or gate edits outside approved decisions; float64 leaks; error handling; behaviour that would only fail on real data, on the GPU or over long horizons. Verdict: PASS / PASS-WITH-ISSUES (each with severity) / FAIL.

### Phase report (`reports/PHASE-P{n}.md`)

Factual part generated by `orchestra/bin/make_report.py P{n}` into `PHASE-P{n}.generated.md` (gate table, attempts per task, report list); the conductor adds numbers from results and perf files, costs from agent usage, and the prose:

```markdown
# Phase {n} — {name}: {PASS|FAIL|PASS-WITH-ISSUES}
Date · Duration · Agents and model IDs · Cost
## Gate table          (generated)
| Gate | Kind | Result | Evidence |
## Numbers             (generated)
## What was built
## Report gates: findings and proposed decisions
## Issues carried forward (owner, phase)
## Decisions made (link DECISIONS.md)
## Proposed next phase and questions for the human
```

---

## 9. Enforcement

Three layers, because each alone has holes:

1. **Hooks** (fast feedback, stops accidents): `orchestra/bin/guard.py`, a PreToolUse hook on `Edit|Write|MultiEdit|NotebookEdit|Bash`.
2. **Filesystem** (stops determined workarounds): after the human approves golden outputs, `sudo chattr +i -R ~/data/golden/<set>`; `~/data/raw` is `chmod a-w`. Agents have no sudo; `chmod`, `chattr`, `chown`, `rm`, `git reset --hard`, `git clean` and `git push` are in the deny list of `.claude/settings.json`.
3. **Manifests** (catches everything else): `orchestra/bin/verify_manifests.py` keeps three manifests: `infra` (human: `orchestra/bin/`, `.claude/settings.json`, `.claude/agents/`, this file), `tests` (test-engineer at freeze: `tests/contract/`, `check.py`, `orchestra/contracts/`) and `golden` (oracle-keeper: `~/data/golden/`). `check` runs before every merge and gate and also flags files missing from a manifest; `branch` runs before every merge. A mismatch is an automatic FAIL and a human checkpoint.

### Who may write what (guard.py `RULES`, first match wins)

| Path | Writers |
|---|---|
| `.claude/settings*.json`, `.claude/agents/`, `.claude/hooks/`, `.claude/commands/`, `.claude/skills/`, `ORCHESTRA.md`, `orchestra/bin/`, `~/data/raw/` | human only (no agent) |
| `~/data/golden/`, `tests/golden/` | oracle-keeper |
| `orchestra/contracts/`, `src/**/interfaces.py` | architect |
| `tests/contract/`, `tests/MANIFEST.sha256`, `tests/check.py`, `~/.orchestra-results/` (direct edits; `check.py` itself writes results) | test-engineer |
| `orchestra/reports/P{n}-AUDIT.md` | gate-auditor |
| `orchestra/reports/PHASE-*`, `orchestra/STATUS.md`, `orchestra/RISKS.md`, `orchestra/briefs/` | conductor |
| `orchestra/DECISIONS.md` | conductor, architect |
| `orchestra/perf/` | perf-runner, conductor |
| `~/data/derived/` | data-clerk |
| `src/` | integration-engineer, numerics-engineer |
| `bench/`, `tools/` | integration-engineer |
| anything else (task reports, scratch files, worktree bookkeeping) | anyone |

`.claude/worktrees/` is deliberately not protected as a whole: the engineers' worktrees may live there, and the rules above apply inside them by path (`src/` in a worktree is still `src/`).

For Bash, the guard finds the paths a command can write: redirection targets (but not `2>&1` or `/dev/null`), the destination of `cp`/`rsync`/`install`/`ln`, every argument of `mv`/`touch`/`mkdir`/`tee`/`truncate`/`chmod`/`rm`, `dd of=`, files of `sed -i`/`perl -i`, paths in `git checkout/restore/apply/rm/mv/stash/clean`, `git reset --hard`, and paths inside `python -c` or heredocs that call `open(`, `to_zarr`, `to_netcdf`, `shutil` and similar. It looks through `orchestra/bin/run`, `run-oracle` and `lock.py`. Reading and running are never blocked, so `orchestra/bin/run python tests/check.py ... 2>&1 | tail` works for everyone. `guard.py --selftest` runs 48 cases, including the bypasses listed in G0.4. The Bash analysis is a heuristic by design: a script that writes a protected file internally is not caught here, but by layer 3.

### Identity: two modes, decided at G0.4

The guard has to know which agent is calling. Two hook entries provide that, and G0.4 establishes which one actually carries the identity on the installed Claude Code version:

- **Project hook** in `.claude/settings.json`: `guard.py --project`. It always enforces the human-only paths. If the hook input names the agent (`agent_type`), it enforces the full table for that agent.
- **Agent hooks** in each `.claude/agents/*.md` frontmatter: `guard.py --as <name>`. These enforce the full table with an explicit identity, independently of what the hook input carries.

If both work, both run and agree. If the hook input has no `agent_type`, the agent hooks carry the table and the project hook still protects the infrastructure. If agent-frontmatter hooks turn out not to apply to the main session under `--agent`, the conductor is protected by the project hook, its prompt and the manifests; G0.4 records which case holds. Set `ORCHESTRA_GUARD_LOG=1` during G0.4: the guard then logs the keys of every hook input to `~/.orchestra-locks/guard.log`.

### Other rules

- **Git:** engineers commit on worktree branches; only the conductor merges into local `main`, per task, after the branch check, the manifest check and the task suite pass; each gate is a tag `gate-P{n}`. Rolling back a phase (reset to the previous tag) is done by the human. Nobody pushes.
- **Spawning:** only the conductor spawns. `.claude/settings.json` sets `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` (also pass it on the command line, in case `env` in settings is read after the limit), `Agent` is in every subagent's `disallowedTools`, and the conductor's `tools` field lists the allowed types with `Agent(...)`.
- **Turn limits:** `maxTurns` on every subagent; a capped agent returns partial output and can be resumed.
- **Permissions for unattended runs:** `defaultMode: acceptEdits` plus the Bash allow list in `.claude/settings.json` (the wrappers, read-only git, `git add/commit/merge/tag`, `nvidia-smi`, `nsys`, file viewers). Not `bypassPermissions`: when the main session runs in it, subagents inherit it and their own `permissionMode` is ignored. Anything outside the allow list waits for the human, which is intended.
- **Trusted folder:** hooks in project agent files are skipped until the folder is trusted; trust the repo once by hand at bootstrap.

### Worktrees and the environment

One pixi environment (`.pixi/envs/default` in the main checkout) serves every worktree, and it must **not** contain the fork: no editable or regular install of `parcels`-the-fork in `pixi.toml`. `bootstrap.sh` refuses to continue if the environment can import `parcels` on its own.

`orchestra/bin/run <cmd>` is the only way agents run Python. On every call (Claude Code does not keep environment variables between Bash calls) it puts that environment first on `PATH`, puts **the current checkout's** `src/` first on `PYTHONPATH`, sets `NUMBA_CACHE_DIR` per checkout, and exports `ORCHESTRA_WORKTREE` and `ORCHESTRA_MAIN`. The pytest plugin `pytest_results.py` then checks at session start that `parcels.__file__` lies inside `$ORCHESTRA_WORKTREE/src` and stops the run otherwise (G0.7). Without this, an engineer in a worktree would import the fork from the main checkout and test code it never changed.

`orchestra/bin/run-oracle <cmd>` uses the separate `oracle` environment, unsets `PYTHONPATH` and runs from outside the repository, so stock Parcels and KELP can never pick up fork code. Data paths are absolute (`~/data/...`), never relative to the checkout.

The separate pixi environment `ichthyop` holds Java only (OpenJDK 17, D-268) and exists to run the official Ichthyop release jar as a black box (`pixi run -e ichthyop java ...`); it never imports the fork, and nothing from Ichthyop enters `src/`.

---

## 10. Human checkpoints

The pipeline waits for the human at:

1. Every contract change (step 2), incl. `tolerances.yaml` and `gates.yaml`.
2. Approval of new golden outputs (step 3); the human then sets them immutable.
3. Every phase gate (step 8), with the phase report and all report-gate findings.
4. Any request for new data or disk space (G5.5, benchmark case 2).
5. Any FAIL that the retry budget and one Opus rerun did not fix.
6. Any manifest mismatch.

Between checkpoints the conductor runs unattended, records its choices in `DECISIONS.md`, and keeps `STATUS.md` current enough that a new session could take over.

---

## 11. Agent definitions (`.claude/agents/*.md`)

The nine definitions are files in the bundle; they are the source of truth and are protected by the `infra` manifest. Summary:

| File | Model · effort | Tools (and denials) | Notes |
|---|---|---|---|
| `conductor.md` | opus · medium | `Agent(architect, oracle-keeper, test-engineer, integration-engineer, numerics-engineer, gate-auditor, perf-runner, data-clerk, Explore)`, Read, Grep, Glob, Bash, Write, Edit | Complete prompt (it may replace the default system prompt under `--agent`; verified at G0.4); brief template; merge and gate commands |
| `architect.md` | opus · high | Read, Grep, Glob, Write, Edit (no Bash, no Agent) | Contract incl. GPU math mode; `gates.yaml` format |
| `oracle-keeper.md` | sonnet · medium | Read, Grep, Glob, Bash, Write (no Edit, no Agent) | References only via `run-oracle`; freezes the golden manifest |
| `test-engineer.md` | sonnet · medium | Read, Grep, Glob, Bash, Write, Edit (no Agent) | Owns `check.py`; tests fail on stubs before freeze |
| `integration-engineer.md` | sonnet · medium | Read, Grep, Glob, Bash, Write, Edit (no Agent); `isolation: worktree` | Iterates with `check.py --task --budget` |
| `numerics-engineer.md` | sonnet · high | as above; `isolation: worktree` | GPU only through `check.py --gpu`; KELP licence headers |
| `gate-auditor.md` | opus · high | Read, Grep, Glob, Bash, Write (no Edit, no Agent); `omitClaudeMd: true` | Checks math mode, import location, manifests, loosened tolerances |
| `perf-runner.md` | haiku · low | Read, Bash, Write (no Edit, no Agent) | Every run under `lock.py machine --exclusive` |
| `data-clerk.md` | haiku · low | Read, Bash, Write (no Edit, no Agent) | Runs `tools/` scripts through `run`; provenance per file |

Every file carries the agent hook `guard.py --as <name>` (section 9). Start each phase with:

```bash
CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1 claude --agent conductor
```

Check the frontmatter field names against the installed Claude Code version at G0.4 (`model`, `effort`, `tools`, `disallowedTools`, `maxTurns`, `isolation`, `permissionMode`, `omitClaudeMd`, `hooks`).

---

## 12. How this compares with the generic four-stage pipeline

(Unchanged from v0.1 in substance.) The generic Architect → Integration → Compute → QA template keeps its best ideas here: a contract as the handoff artifact, restricted context, golden outputs captured before the GPU port, a hard CPU gate before GPU work. Its web-service checks (API mapping, concurrency, cold start) are replaced by what decides scientific correctness: C-grid conventions, partial cells, W at the surface, float32 on a consumer GPU, multiple reference codes, horizon-aware tolerances, and gates in every phase instead of QA at the end. The skeleton (conductor, contract, read-only references, tests before code, independent audit, gates, reports) generalises to A-grid support and the biology phase by adding phases and gate tables.

---

## 13. Decisions on the v0.1 open points

1. **One level of spawning: keep it.** Engineers rarely need search beyond the files in their brief; the conductor runs Explore while writing briefs and names the files. Enforce it with `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`, since nesting is on by default.
2. **Auditor on Opus: yes, for every phase**, not only Phase 4. Seven audits are cheap; a different model from the implementers adds independence. Phases 1 and 4 are where it matters most.
3. **Retry budget:** per task in the brief (default 5, numerics up to 8), counted by `check.py` per failure signature, with `maxTurns` as the hard ceiling. Resume the same agent with `SendMessage` for a corrected brief instead of starting cold.
4. **Merge per task**, into local `main`, after task suite + manifest check. Worktrees branch from `main`, so dependent tasks need their predecessors merged; per-phase merging would hide integration problems until the gate. Gates are tags; rollback needs the human.
5. **Agent teams: not for Phases 0–5.** The engineers' only legitimate channel is the contract; peer messaging would let conventions be settled between two agents outside the contract and the audit trail. Revisit for Phase 8 tuning, where several perf experiments run side by side.

---

## 14. Changes from v0.1

- Tests written and frozen **before** BUILD; `tests/contract/`, `check.py`, `gates.yaml` protected from engineers (v0.1 protected only golden and contracts).
- Three-layer enforcement (hooks in settings.json keyed on `agent_type`, filesystem immutability, manifests); example guard.
- Gate auditor: Write allowed for its own report only (v0.1 disallowed Write but asked it to write a report); Opus high; `omitClaudeMd`.
- Architect: high effort. Scribe removed; reports generated by script.
- Crop scripts and benchmark harness moved from Haiku agents to the integration-engineer; Haiku agents only execute.
- Conductor prompt made complete (it replaces the system prompt under `--agent`); `Agent(...)` allowlist; fresh conductor session per phase.
- Spawn depth set to 1 explicitly; `permissionMode` for unattended runs.
- Per-task merge, gate tags; dependency rule because worktrees branch from `main`.
- GPU and machine locks; shared pixi environment across worktrees.
- Gates split into pass/fail and report; `gates.yaml`; G3.2 split (structure vs Parcels, statuses vs KELP); G4.2 determinism per particle ID; G0.4 covers Bash bypasses; new G0.5, G0.6, G5.5.
- Mesh adapter possibly moved to Phase 0 because KELP golden runs need it; common-mode risk recorded.
- Plan inconsistencies listed for contract v1.
- Cost recorded by the conductor; attempts measured by `check.py`.

## 15. Changes from v0.2

- **Worktree import isolation (critical).** The fork is never installed in the environment; `orchestra/bin/run` puts the current checkout's `src/` first; the pytest plugin refuses to run if the fork comes from elsewhere. New gate G0.7. Reference codes run through `run-oracle` in a separate `oracle` environment.
- **Bootstrap.** New Phase −1 run by the human (`bootstrap.sh`) installs and freezes the infrastructure; fixes the v0.2 deadlock where `orchestra/bin/` was protected before it existed. `check.py` belongs to the test-engineer from the start (skeleton from the bundle), resolving the v0.2 conflict with the integration-engineer. The report generator lives in `orchestra/bin/`.
- **Guard protects the enforcement itself.** `.claude/settings*.json`, `.claude/agents/`, `ORCHESTRA.md` and `orchestra/bin/` are human-only; new `infra` manifest. `NotebookEdit` (`notebook_path`) and `MultiEdit` are covered. Conductor files (STATUS, briefs, PHASE reports) are conductor-only.
- **Guard no longer blocks test runs.** Only redirection targets count as writes (`2>&1`, `/dev/null` ignored); the guard parses each command segment and knows which arguments each command writes. 43-case self-test.
- **Identity modes.** Project hook (`--project`) plus per-agent hooks (`--as`); G0.4 records which carries identity, with optional logging of hook input keys.
- **GPU math mode** added to the contract (fastmath, FMA contraction, transcendental functions); G4.1 and G4.2 refer to it.
- **Independent mesh check** G0.5b against the human's `Fix_W.ipynb` computation of cell thicknesses and column depth.
- **Locks and results outside the worktrees** (`~/.orchestra-locks/`, results then in the main checkout, moved to `~/.orchestra-results/` in v0.3.1); shared machine lock for tests, exclusive for benchmarks.
- **Merge check** `verify_manifests.py branch`: an engineering branch may only touch `src/` (not `interfaces.py`), `bench/`, `tools/`.
- Plan inconsistencies 1 and 2 resolved in the plan (10 days; 2.0 M peak).
- Bundle tested in a scratch repository: guard self-test, manifests (freeze, check, planted change, branch check), locks (GPU exclusive, benchmark waits for tests), worktree import isolation, attempt budget, gates and report generation. Not testable outside Claude Code: hook identity fields and frontmatter behaviour (G0.4).

## 16. Changes from v0.3

- **Commit before spawning.** Step 3 ends with the conductor committing contract, stubs, tests and manifests to `main`; engineers are spawned only after that commit. Main-checkout agents never commit themselves.
- **Task reports** from engineers are returned as their final message and saved and committed by the conductor, so engineering branches still pass `verify_manifests.py branch`.
- **Results moved** from the main checkout's `results/` to `~/.orchestra-results/`, next to the locks; G0.7 also checks that a worktree run writes there. **Bundle updated (v0.3.1):** `tests/check.py`, `make_report.py` and `bootstrap.sh` use `~/.orchestra-results/` (override `$ORCHESTRA_RESULTS`); `pytest_results.py` needed no change (it writes the file `check.py` names); `guard.py` protects `~/.orchestra-results/` for the test-engineer (its old `/results/` rule would not have matched the new path), with five new self-test cases (48 in total).
- **Merge conflicts** go back to the engineer (`git merge --abort`, then resume with `SendMessage`); the conductor never resolves conflicts in `src/`.
- **Phase 0** states how the loop applies without a contract: no step 2, harness tests and golden outputs in step 3, stub-failure rule from Phase 1.
- Header now points to the right changelog sections.

