# P2-T1b Contract v1: Phase 2 rows — architect (opus, high, maxTurns 120), main checkout
Part B of the Phase 2 contract step (D-049). Part A (P2-T1a, D-048 amendments) is done: read its report
orchestra/reports/P2-T1a-architect.md first and keep its edits. Both drafts go to the human together at checkpoint 1.
Everything you write is DRAFT, "pending human (checkpoint 1, Phase 2)".

TURN DISCIPLINE: turns 1-20 read only the files listed (excerpts as given). By turn 24 write skeletons (MERGE_SPEC
"Contract v1 (Phase 2 rows)" headings with draft marks; gates.yaml P2 key; stub signatures). Then fill one item per
edit. Keep the last 4 turns for the report; if anything remains, stop at a consistent state and list it.

Goal: everything MERGE_SPEC v1.21 (MERGE_SPEC.md:776-802) leaves to the Phase 2 contract step, so that the oracle-keeper,
test-engineer and engineers can work on Phase 2 (ORCHESTRA.md section 7: G2.1 10k particles over 10 days match pure
KELP within tolerances.yaml; G2.2 status codes map one to one on designed edge cases; G2.3 a user script differs from a
stock Parcels script only in the kernel name). Items:
1. gates.yaml P2: G2.1, G2.2, G2.3; kind P; suite (proposed name kelpstep), test-file prefixes per the naming rule
   (gates.yaml:42-44), gpu false. Fix the "proposed" test names in tolerances.yaml P2 (:673-785) to match. Include the
   I2-1 / I6-1 / I6-2 / I2-2 tests from P2-T1a in a gate (P2-T1a proposes where; settle it).
2. G2.3: a tolerances/gates entry that defines the diff test exactly: which stock script (candidates: oracle/golden_parcels.py
   = stock Parcels v4 on the Peru W10 data with AdvectionRK4_3D; docs/paper-v4/usecase_run_script.py), where the fork's
   copy lives, what "differs only in the kernel name" means mechanically (token diff, allowed import line?), and that the
   fork script runs and produces trajectories. Also how the run config (w_source / w_surface, defaults per P2-T1a) is
   passed without breaking G2.3 (the default applies; parity tests set continuity + residual explicitly).
3. The KELP kernel's user-facing name and signature (OPEN item for the human if it is a real choice: e.g. a Parcels
   kernel object in parcels.kernels vs a separate entry point), how it plugs into Kernel / ParticleSet.execute
   (src/parcels/_core/kernel.py:63-200, particleset.py:343), what the fork does with the converted mesh / fluxes /
   continuity W (Phase 1 functions), and the time bracket (v1.16 T1-T5; KELP tracking._resolve_time_bracket).
4. Phase 2 interface stubs (typed signatures, shapes, dtypes, units, docstrings, raise NotImplementedError, explicit
   binding as D-046 with new implementation module names; never bind them to Phase 1 modules): the KELP step kernel
   (CPU, Numba njit allowed), the SoA particle container of v1.13 (ST1-ST8), status derivation of v1.12 (S1-S12; KELP
   pair stored, Parcels state derived), the bracket function of v1.16 T2, and the T/S/W wet-point refusal of v1.7 L3
   "from Phase 2" (name the function and its test). Say which engineer owns each (integration-engineer: wrapper, SoA,
   run loop, status mapping; numerics-engineer: the step kernel, Numba port of KELP's nemo_cgrid3d_step RK4 path).
5. Fixture formats for the oracle-keeper (paths under ~/data/golden/p2/, variables, dtypes, which KELP calls make them,
   unmodified KELP via orchestra/bin/run-oracle): KELP per-step fixture (P2.G2.1 per_step: 11 starting states at
   t = 0, 24, ..., 240 h), KELP edge-case fixture (G2.2 cases v1.12 S1-S11, 3 steps each), time-bracket fixture.
   Script hashes in PROVENANCE (audit I5-1). Also the I2-6 golden-content check of ~/data/golden/p0/kelp before G2.1
   (a P entry, test-engineer).
6. OPEN-13 (a) consequence: what a user kernel writing x, y, z does (v1.13 :662-668).
7. Tracer sampling (v1.21 :784, v1.10 :548-556): needed by any Phase 2 gate? If not, defer it explicitly with the
   phase it moves to; if yes, rule and fixture.
8. R-006 stays with Phase 3 (state it).
Rules: no change to any existing P0/P1 abs, rel, metric, subset, horizon, test path or gate membership; existing P2/P4
numbers stay unless you find them inconsistent with the Phase 2 design — then do not change them, raise an OPEN item.
Change-log line "P2-T1b, reason D-049" in every file you edit. Real choices: OPEN-n (continue after P2-T1a's numbers)
with a recommended option. Propose DECISIONS entries as text in your report (do not edit DECISIONS.md).
Files to read (only these):
1. orchestra/reports/P2-T1a-architect.md; orchestra/DECISIONS.md D-033..D-038 (:366-425), D-046 (:490-502), D-048, D-049.
2. ORCHESTRA.md :160-191 (section 6), :229-245 (Phase 2, 3 gates).
3. orchestra/contracts/MERGE_SPEC.md :1-60, :540-560, :558-802; tolerances.yaml :1-60, :660-802; gates.yaml :1-48,
   :160-270.
4. src/parcels/kelp/interfaces.py :1-60, :230-300 (binding); src/parcels/gpu/interfaces.py :1-65, :245-315.
5. E = /home/danliba/parcels-gpu/.pixi/envs/oracle/lib/python3.13/site-packages: E/kelp/numerics/nemo_cgrid.py :1-60,
   :292-500; E/kelp/numerics/integrators.py :6005-6035; E/kelp/core/particles.py :1-80, :150-230;
   E/kelp/tracking.py :170-190, :940-960, :2690-2760.
6. Fork front end: src/parcels/_core/kernel.py :60-200; src/parcels/_core/particleset.py :330-420;
   src/parcels/_core/statuscodes.py (all); src/parcels/kernels/_advection.py :1-70; src/parcels/kernels/__init__.py.
7. oracle/golden_parcels.py, oracle/golden_kelp.py (all; short); tests/contract/expected_ids/ (list only).
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; src/parcels/**/interfaces.py
(new interfaces.py files allowed where you justify the package; no other files).
Contract sections: MERGE_SPEC v1.7 L3, v1.10, v1.12-v1.21; tolerances P2; gates P2.
Tests that must pass: none (no Bash); YAML valid; stubs importable (no import of kelp; no import of implementation
modules that do not exist yet: bind only names whose module exists, or state the binding rule for missing modules
so that tests FAIL, not SKIP, on stubs).
Attempt budget: one session. Dependencies: P2-T1a.
Out of scope: P3+ rows except where Phase 2 stubs must name them; GPU (Phase 4); benchmark/P2b.
Report: final message -> orchestra/reports/P2-T1b-architect.md (section 8 template): every new entry/stub with
file:line, OPEN items with recommendation, proposed DECISIONS text, the oracle-keeper fixture list, the test-engineer
inputs (suite, files, test ids per gate), and the BUILD split (task, engineer, files, dependencies).
