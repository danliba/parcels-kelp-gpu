# DRAFT r1, pending human (CP1): ORCHESTRA.md section 7, Phase 6

Written 2026-12-16 by the architect (P6-T1). Reason: D-267 (f) ("the architect drafts the ORCHESTRA section in
orchestra/drafts/; at CP1 the conductor gives the human one ready command that inserts the approved draft into
ORCHESTRA.md before "### Benchmark""), with orchestra/PHASE6-DECISIONS.md and D-267 / D-268 as decision input.
Contract rows: MERGE_SPEC.md part "Contract v1 (Phase 6 rows) — DRAFT r1 (P6-T1)" (v1.82-v1.94); draft gates and
tolerances: group P6 in orchestra/contracts/gates.yaml and tolerances.yaml.

The text between the two markers below is self-contained and is what the insertion command copies, unchanged, to
the line before "### Benchmark (at G0.3, G4.6 and at the end)" in ORCHESTRA.md. Everything outside the markers
(this preamble and the closing notes) is for the human and is not inserted.

<!-- BEGIN PHASE 6 SECTION -->
### Phase 6 — Larval biology
Agents: architect (Phase 6 contract rows, gates and tolerances; interface stubs in r2 after CP1), oracle-keeper
(fixtures F-T temperature sampling from KELP, F-SUN sunrise / sunset reference, F-KZ synthetic Kz files with fill
and negative values, F-PROTO prototype release set, F-ICH Ichthyop reference outputs), test-engineer (suites `bio`
on the CPU and `biogpu` on the GPU), integration-engineer (settings, readers, ring members, host tables, output
columns, checkpoint, the recruitment script `tools/recruitment.py`, the Ichthyop configurations and runs),
numerics-engineer (biology device functions, their CPU twin, the hooked kernel variant), data-clerk (October 2013
forcing on Wc; the real NEMO Kz file only when the human downloads it), gate-auditor. Decision input:
`orchestra/PHASE6-DECISIONS.md` with D-267 and D-268 (binding; the contract holds equation forms only, every biology
number is a run setting, D-267).

**How the loop applies in Phase 6.**
- Step 2 is the Phase 6 contract (MERGE_SPEC v1.82-v1.94). The human answers the OPEN-P6 items at CP1; at most two
  drafts per contract item, then the item returns to the human as a decision; questions are parked, never chosen by
  an agent (D-267). No checkpoint-2 work (fixtures, tests) starts before the human has answered CP1 (D-268 (3)).
- Step 3 (golden and tests) runs once for the phase and is frozen at CP2. Tests that need Exp A/B read the release
  set from F-PROTO, so they can be frozen before Exp A/B is defined; F-PROTO is built at BUILD task 6 (D-268 (2)).
- Step 4 (BUILD) is incremental, in this order, **one task merged before the next starts**: (1) temperature
  sampling; (2) stage, age, length, growth, lethal temperature, death records, output columns and checkpoint;
  (3) sunrise / sunset table and diel vertical migration; (4) vertical random walk with constant Kz, then the Kz file
  option on synthetic files; (5) corrected W (Wc: continuity + fixw) everywhere; (6) the October 2013 Exp A/B
  prototype (Exp A/B defined by the human before this task, D-268 (2)); (7) the recruitment script, the Ichthyop
  runs and the comparison. A task may be split into an integration part and a numerics part; both are merged before
  the next task starts.
- **Every task suite contains a CPU vs GPU bitwise test** for the process it adds (gate G6.5's file of that process,
  G6.7 for task 6): the CPU twin and the GPU device function on identical inputs give bit-identical outputs.
  Biology uses no transcendental function on the device (sunrise / sunset and every other such formula is computed
  on the host and passed to both paths, D-267), so this holds under the approved math mode. Whole CPU and GPU runs
  still differ in positions within P4.G4.1 (libdevice vs libm cos in the kinematic step), so the prototype's "bitwise
  at each step" is a per-step replay (OPEN-P6-1).
- Every run, test and fixture that advances larvae uses Wc (continuity + fixw); a biology run with `parity = true`
  is refused (D-248, D-249).
- Steps 5-8 run unchanged. The phase gate rule: `check.py gates P6` PASS, and the conductor and the human accept
  the report gates G6.8 and G6.9; `check.py gates P5c` still PASSes at the phase head.

| Gate | Kind | Check |
|---|---|---|
| G6.1 | P | Temperature sampling (CPU): KELP's rule on F-T, time blend at the step end, land and NaN cases, the temperature file and variable-name settings |
| G6.2 | P | Stage, age, length and linear growth (food off); lethal temperature after D consecutive hours (D = 0 instant); death records (cause, frozen position, time from the age) and their KELP codes |
| G6.3 | P | Sunrise / sunset from latitude, longitude and the UTC date against an independent reference; diel migration without overshoot, the floor rule, v_max = 0 and the instant move |
| G6.4 | P | Vertical random walk (Visser, with the dKz/dz term): constant Kz with an exactly zero correction; Kz file cleaning (fill = land, negatives → 0), interpolation, sub-steps, RNG keys, the boundary rule; Visser's well-mixed test with synthetic Kz files, including a test that the naive scheme fails |
| G6.5 | P | CPU vs GPU bitwise per process on identical inputs; the hooked biology kernel scanned under the math mode; bytes per slot with biology; biology with neutral settings leaves the kinematics bit-identical |
| G6.6 | P | Biology settings and refusals; Wc everywhere; biology output columns readable by stock tooling; the recruitment script on synthetic fork and Ichthyop tables |
| G6.7 | P | October 2013 prototype: CPU vs GPU at every step (replay, bitwise), checkpoint / resume and slot-permuted reruns bit-identical per particle ID |
| G6.8 | R | Exp A/B prototype: survival by cause, stages and lengths, depth by day / night and stage, dispersal, whether Exp A vs B depends on behaviour; full CPU vs GPU position differences |
| G6.9 | R | Ichthyop comparison on Wc (October 2013): setup facts, dispersal, survival, depth distributions, connectivity, recruitment by the same script; values and distances, no thresholds in Phase 6 |

**Ichthyop reference runs (closes plan inconsistency 4 of section 6).**
- Clean room: Ichthyop's documentation and the papers named in `PHASE6-DECISIONS.md` only, never its source code;
  no Ichthyop code, configuration template text or output enters `src/`.
- Black box: the official release jar is run as a program; comparison is statistical only (no per-particle or
  bitwise comparison).
- Install: a separate pixi environment `ichthyop` (Java, openjdk) and the official release jar outside the
  repository, version and sha256 recorded; no sudo. Done for v3.4.2 per D-268 (environment in `pixi.toml`, jar in
  `~/opt/ichthyop/v3.4.2/`). Any later environment change is the human's (`pixi add` / `pixi remove` are denied to
  agents). Agents run it only through that environment (`pixi run -e ichthyop java ...`); if the Bash allow list does
  not cover that command, the run waits for the human.
- Licence: read from the release (GPL-3.0) and recorded in the G6.9 report; accepted for black-box use by the human
  (D-268).
- Wc: Ichthyop runs on the corrected W (W_fixed); how Ichthyop gets it is OPEN-P6-14, shown by a probe before the
  comparison runs.
- Configuration equivalence: same forcing, release, time step (or the nearest Ichthyop allows) and biology settings;
  Ichthyop processes the fork does not have are switched off. The table (fork setting ↔ Ichthyop parameter) is part
  of the G6.9 report.
- References: Ichthyop outputs, configurations, command lines, versions and sha256 go to
  `~/data/golden/p6/ichthyop/` with PROVENANCE (oracle-keeper), approved by the human (OPEN-P6-19, recommended at
  CP3).

**Checkpoints.** CP1: the Phase 6 contract (MERGE_SPEC v1.82-v1.94, gates and tolerances group P6, this section, the
OPEN-P6 answers); after approval the conductor gives the human one command that inserts this section before
"### Benchmark", refreezes `infra` and commits. CP2: golden fixtures (F-T, F-SUN, F-KZ) and the frozen `bio` and
`biogpu` tests; F-PROTO and F-ICH are approved when they are built (task 6, task 7). CP3: the Phase 6 gate, with the
phase report and the G6.8 and G6.9 findings. Section 10's other checkpoints apply unchanged (new data or disk,
including the real NEMO Kz file; exhausted retries; manifest mismatches).
<!-- END PHASE 6 SECTION -->

## Other ORCHESTRA.md edits this section implies (the human's text; none made by the architect)

1. Section 6, line "Out of scope, listed explicitly: A-grid, unstructured meshes, biology, Ichthyop source code.":
   "biology" is in scope from Phase 6 (D-267); "Ichthyop source code" stays out of scope (clean room). Suggested:
   "Out of scope, listed explicitly: A-grid, unstructured meshes, Ichthyop source code (biology: Phase 6)."
2. Section 6, plan inconsistency 4 (Ichthyop reference runs deferred to Phase 6): can be marked as taken up by Phase 6
   (MERGE_SPEC v1.82 PI1, gate G6.9), struck through when the G6.9 report is accepted, as items 1 and 2 are.
3. Section 6 table, row "GPU math mode": unchanged; the Phase 6 rows restate it for biology (MERGE_SPEC v1.82
   MB1-MB7: no transcendental function in biology device code, sun times on the host).
4. Section 9 "Who may write what": no new path is needed (`tools/` for the recruitment script and the Ichthyop
   configurations, integration-engineer; `~/data/golden/p6/` for the Ichthyop references, oracle-keeper). If the
   human wants the Ichthyop jar under a protected path, that is a new row. The Bash allow list in
   `.claude/settings.json` may need `pixi run -e ichthyop` (human only).
5. Section 9 "Worktrees and the environment": one sentence that the `ichthyop` environment exists only to run the
   Ichthyop jar and never imports the fork (D-268).
