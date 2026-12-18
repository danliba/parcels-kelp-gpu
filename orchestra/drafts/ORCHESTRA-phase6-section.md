# DRAFT r2, CP1 answered (D-270), pending the human's final OK: ORCHESTRA.md section 7, Phase 6

Written 2026-12-16 by the architect (P6-T1, r1). Reason: D-267 (f) ("the architect drafts the ORCHESTRA section in
orchestra/drafts/; at CP1 the conductor gives the human one ready command that inserts the approved draft into
ORCHESTRA.md before "### Benchmark""), with orchestra/PHASE6-DECISIONS.md and D-267 / D-268 as decision input.
r2 written 2026-12-16 by the architect (P6-T1b2, continuation of P6-T1b), reason D-270 (the human's CP1 answers: F1
per-step replay, whole runs compared statistically; F2 fixed dt; F4 three tolerances approved, set before data; F5
DEAD 5 and cause 3 on the condition that biology off changes nothing; OPEN-P6-1..16, 18, 19 decided, 17 parked;
OPEN-P6-20 output columns; the insert script also makes the three other ORCHESTRA edits, so it stays one command).
Changes r1 -> r2 (dated 2026-12-16, reason D-270 unless stated): section text updated for D-270 (OPEN-P6-1 settled,
F5 condition and gate G6.10, F4 "set before data", OPEN-P6-21 / -22 named as open); the word "DRAFT" removed from
between the markers (the inserted text is the approved one); the r1 list "Other ORCHESTRA.md edits" replaced by the
three exact edits below (D-270 "ORCHESTRA"); r1's items 3 and 4 of that list (no edit needed) kept as notes. The r1
text is in commit 85afd74f.
Contract rows: MERGE_SPEC.md part "Contract v1 (Phase 6 rows) — DRAFT r2 (P6-T1b), CP1 answered (D-270)"
(v1.82-v1.95); gates and tolerances: group P6 in orchestra/contracts/gates.yaml and tolerances.yaml (DRAFT r2).
2026-12-17, P6-T1e (architect), reason D-273 / D-274 (final OK given; MERGE_SPEC v1.96): section text synced minimally (v1.96, decision input, OPEN-P6-21 / -22 answers, F-T, G6.1 water-only row, CP1 final OK); "pending the human's final OK" in the title above is superseded.
2026-12-17, P6-T1g (architect), reason D-276 (CP2 answers; MERGE_SPEC v1.97): contract range "v1.82-v1.96" -> "v1.82-v1.97" (three places) and one NEW table row G6.4b (report only, never gates, D-276 Q4); the G6.10 row needed no change (its words cover the new F-OFF starting set). Insert markers unchanged.

The text between the two markers below is self-contained and is what the insertion command copies, unchanged, to
the line before "### Benchmark (at G0.3, G4.6 and at the end)" in ORCHESTRA.md. Everything outside the markers
(this preamble and the edits after the END marker) is for the human and the conductor's script and is not inserted
as a block.

<!-- BEGIN PHASE 6 SECTION -->
### Phase 6 — Larval biology
Agents: architect (Phase 6 contract rows v1.82-v1.97, gates and tolerances group P6, interface stubs in
`parcels.gpu.bio` and `parcels.gpu.cuda.bio`), oracle-keeper (fixtures F-T temperature sampling with KELP's values and
the contract's water-only values (VG1a), F-SUN
sunrise / sunset reference, F-KZ synthetic Kz files with fill and negative values, F-OFF the outputs of the build
before Phase 6 for the biology-off gate, F-PROTO prototype release set, F-ICH Ichthyop reference outputs),
test-engineer (suites `bio` on the CPU and `biogpu` on the GPU), integration-engineer (settings, readers, ring
members, host tables, output columns, checkpoint, the recruitment script `tools/recruitment.py`, the Ichthyop
configurations and runs), numerics-engineer (biology device functions, their CPU twin, the hooked kernel variant),
data-clerk (October 2013 forcing on Wc; the real NEMO Kz file only when the human downloads it), gate-auditor.
Decision input: `orchestra/PHASE6-DECISIONS.md` with D-267, D-268, the CP1 answers D-270 and the final OK D-273 (binding; the contract
holds equation forms only, every biology number is a run setting, D-267). General rule (D-267): when a formula would
break bitwise CPU = GPU, it is computed on the host and the result is passed to both paths, rather than simplifying
the science.

**How the loop applies in Phase 6.**
- Step 2 is the Phase 6 contract (MERGE_SPEC v1.82-v1.97). The human answered the OPEN-P6 items at CP1 (D-270); at
  most two versions per contract item, then the item returns to the human as a decision; questions are parked, never
  chosen by an agent (D-267). Exp A/B (OPEN-P6-17) is the human's and is parked until BUILD task 6. With the final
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
- Step 4 (BUILD) is incremental, in this order, **one task merged before the next starts**: (1) temperature
  sampling; (2) stage, age, length, growth, lethal temperature, death records, output columns and checkpoint;
  (3) sunrise / sunset table and diel vertical migration; (4) vertical random walk with constant Kz, then the Kz file
  option on synthetic files; (5) corrected W (Wc: continuity + fixw) everywhere; (6) the October 2013 Exp A/B
  prototype (Exp A/B defined by the human before this task, D-268 (2)); (7) the recruitment script, the Ichthyop
  runs and the comparison. A task may be split into an integration part and a numerics part; both are merged before
  the next task starts.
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
  task from task 1 on, next to the unchanged P2-P5c gates.
- The death time is derived from the age (t_death = t_release + age_steps · dt), which requires a fixed dt: a
  biology run or resume with another dt is refused (D-270 F2).
- Every run, test and fixture that advances larvae with biology uses Wc (continuity + fixw); a biology run with
  `parity = true` is refused (D-248, D-249).
- Steps 5-8 run unchanged. The phase gate rule: `check.py gates P6` PASS (G6.1-G6.7, G6.10), and the conductor and
  the human accept the report gates G6.8 and G6.9; `check.py gates P5c` still PASSes at the phase head.

| Gate | Kind | Check |
|---|---|---|
| G6.1 | P | Temperature sampling (CPU), water cells only (TS2 / TS4, D-273): on F-T equal to KELP where KELP reads a water cell, the contract's value at the recorded KELP differences KD1-KD5; time blend at the step end; no water cell is a counted failure state, never a land value; larvae next to the coast and the bottom never get a land value; the temperature file and variable-name settings |
| G6.2 | P | Stage, age, length and linear growth (food off; closed form within rel 1e-12); lethal temperature after D consecutive hours (D = 0 instant); death records (cause, frozen position, time derived from the age with a fixed dt) and their KELP codes (DEAD 5; left the domain OUTSIDE with cause 3) |
| G6.3 | P | Sunrise / sunset from latitude, longitude and the UTC date against an independent reference (abs 120 s); diel migration without overshoot, the floor rule, v_max = 0 and the instant move |
| G6.4 | P | Vertical random walk (Visser, with the dKz/dz term): constant Kz with an exactly zero correction; Kz file cleaning (fill = land, negatives → 0), interpolation, sub-steps, RNG keys, the boundary rule (perfect reflection); Visser's well-mixed test with synthetic Kz files (rel 0.07), including a test that the naive scheme fails |
| G6.4b | R | Report only, never gates: the well-mixed test run with the production sub-step settings and time step; its value is reported so the error in production settings is known |
| G6.5 | P | CPU vs GPU bitwise per process on identical inputs; the hooked biology kernel scanned under the math mode; bytes per slot with biology; biology on with neutral settings leaves the kinematics bit-identical |
| G6.6 | P | Biology settings and refusals; Wc everywhere; biology output columns (stage, age, length, cause and time of death, temperature at the particle) readable by stock tooling; the recruitment script on synthetic fork and Ichthyop tables |
| G6.7 | P | October 2013 prototype: CPU vs GPU at every step as a replay (bitwise), checkpoint / resume and slot-permuted reruns bit-identical per particle ID |
| G6.8 | R | Exp A/B prototype: survival by cause, stages and lengths, depth by day / night and stage, dispersal, whether Exp A vs B depends on behaviour; whole CPU and GPU runs compared statistically (values and distances, no threshold) |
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

**Checkpoints.** CP1: the Phase 6 contract (MERGE_SPEC v1.82-v1.97, gates and tolerances group P6, this section, the
OPEN-P6 answers; answered 2026-12-16, D-270), then the human's final OK on the second version (2026-12-17, D-273);
with it the
conductor's one command inserts this section before "### Benchmark", makes the three related edits of sections 6
and 9, refreezes `infra` and commits. CP2: golden fixtures (F-T, F-SUN, F-KZ, F-OFF) and the frozen `bio` and
`biogpu` tests; F-PROTO and F-ICH are approved when they are built (task 6, task 7). CP3: the Phase 6 gate, with the
phase report, the G6.8 and G6.9 findings and the Ichthyop golden. Section 10's other checkpoints apply unchanged
(new data or disk, including the real NEMO Kz file; exhausted retries; manifest mismatches).
<!-- END PHASE 6 SECTION -->

## The three other ORCHESTRA.md edits (D-270 "ORCHESTRA"; applied by the conductor's insert script with the same command)

Format for the script: each OLD text is copied exactly from ORCHESTRA.md (main 9d308cae); each NEW text is a single
line (no line break inside). EDIT 1 and EDIT 2 replace the whole OLD LINE with the NEW LINE; EDIT 3 inserts the NEW
PARAGRAPH after the paragraph that starts with the given text, separated from it and from the next line by one blank
line each. Written 2026-12-16, P6-T1b2, reason D-270 (was r1's list "Other ORCHESTRA.md edits this section implies",
items 1, 2 and 5 as suggestions).

EDIT 1 (section 6, ORCHESTRA.md line 181)
OLD LINE:
Out of scope, listed explicitly: A-grid, unstructured meshes, biology, Ichthyop source code.
NEW LINE:
Out of scope, listed explicitly: A-grid, unstructured meshes, Ichthyop source code. Biology is in scope from Phase 6 (section 7, "Phase 6 — Larval biology"; D-267); Ichthyop is used only as a black box (clean room).

EDIT 2 (section 6, plan inconsistency 4, ORCHESTRA.md line 188)
OLD LINE:
4. Ichthyop reference runs: the plan puts them in Phase 0; this file defers them to Phase 6 (needs a JDK and Ichthyop configs, not needed before biology).
NEW LINE:
4. Ichthyop reference runs: the plan puts them in Phase 0; this file defers them to Phase 6 (needs a JDK and Ichthyop configs, not needed before biology). Taken up by Phase 6 (MERGE_SPEC v1.82 PI1, v1.92 IR1-IR6, report gate G6.9; Java and Ichthyop 3.4.2 in the pixi environment `ichthyop`, D-268); closed when the human accepts the G6.9 report at CP3.

EDIT 3 (section 9, "Worktrees and the environment", after ORCHESTRA.md line 378)
AFTER PARAGRAPH STARTING:
`orchestra/bin/run-oracle <cmd>`
NEW PARAGRAPH:
The separate pixi environment `ichthyop` holds Java only (OpenJDK 17, D-268) and exists to run the official Ichthyop release jar as a black box (`pixi run -e ichthyop java ...`); it never imports the fork, and nothing from Ichthyop enters `src/`.

## Notes (not edits)

- Section 6 table, row "GPU math mode": unchanged; the Phase 6 rows restate it for biology (MERGE_SPEC v1.82
  MB1-MB7: no transcendental function in biology device code, sun times on the host).
- Section 9 "Who may write what": no new path is needed (`tools/` for the recruitment script and the Ichthyop
  configurations, integration-engineer; `~/data/golden/p6/` for the Ichthyop references, oracle-keeper). The Bash
  allow-list line for `pixi run -e ichthyop` is the conductor's to give the human (D-270), not part of this file.
