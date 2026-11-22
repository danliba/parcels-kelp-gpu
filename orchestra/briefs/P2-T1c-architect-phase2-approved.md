# P2-T1c Phase 2 contract: fold in the human's approval — architect (opus, high, maxTurns 120), main checkout
The human approved the Phase 2 contract draft (P2-T1a + P2-T1b) at checkpoint 1: orchestra/DECISIONS.md D-052.
Goal: make the draft the approved contract, with the answers and two additions. Edits:
1. Every "DRAFT, pending human (checkpoint 1, Phase 2)" mark written by P2-T1a / P2-T1b in orchestra/contracts/* and in
   src/parcels/{kelp,gpu}/interfaces.py, src/parcels/kelp/run/interfaces.py, src/parcels/gpu/step/interfaces.py ->
   "contract v1, approved 2026-11-22 (D-052)"; "proposed" / "recommended" wording on OPEN-21..OPEN-28 -> approved, with
   the chosen option (all (a)). MERGE_SPEC OPEN tables (v1.22, v1.23) get the resolution column filled.
2. Addition (1), OPEN-24: if PARCELS_KELP_CONFIG is unset, documented defaults apply (production W = continuity +
   fixw); an unmodified Parcels script with the KELP kernel runs without any config file. Check MERGE_SPEC v1.25 C1-C6,
   the load_run_config / resolve_run_config / RUN_CONFIG_ENV docstrings (src/parcels/kelp/run/interfaces.py :47, :99,
   :111) and tolerances P2 G2.3 run_config_resolver (:1037) and user_script_runs (:1011): state the unset case
   explicitly (no file -> defaults, no error; a set variable naming a missing / unreadable file -> error, say which),
   where the defaults are documented (docstring + MERGE_SPEC), and add the unset case to the run_config_resolver
   entry's quantity (a test can check it: env var unset -> (CONTINUITY, FIXW)). No abs/rel/metric change.
3. Addition (2), OPEN-26: contract note (MERGE_SPEC v1.31 tracer paragraph and v1.17/v1.24 where the step / kernel
   design is described): tracer sampling is deferred to Phase 6 on the condition that the step and kernel interfaces
   and the Phase 4 GPU kernel design leave room for sampling T at the particle without redesign. Make it concrete for
   the engineers: what must stay possible (e.g. element index and local coordinates (s, xi, eta) kept per particle after
   the step; a per-record T field slot in the record payload / RecordVelocity-like struct or a documented extension
   point; SoA able to take extra float columns without moving particles), and add a one-line pointer in the docstrings
   of kelp_rk4_step / StepMesh / RecordVelocity (src/parcels/gpu/step/interfaces.py) and KelpParticleSoA /
   build_record_velocity (src/parcels/kelp/run/interfaces.py). Not a gate now; note that the Phase 4 contract step
   must carry it into the GPU design (and state that it is reviewed at the Phase 4 audit).
Rules: no change to any number, metric, subset, horizon, test path, gate membership, suite, signature or binding name
list, except what addition (1) strictly needs (if a signature must change, stop and report it — that would need the
human). Change-log line "P2-T1c, reason D-052" in every file you edit. Do not edit DECISIONS.md.
Files to read: orchestra/DECISIONS.md D-050..D-052 (end of file); orchestra/reports/P2-T1a-architect.md,
P2-T1b-architect.md; the contract files and stubs named above (grep for "pending human (checkpoint 1, Phase 2)").
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; src/parcels/**/interfaces.py.
Contract sections: MERGE_SPEC v1.1 H8, v1.5 W8-W11, v1.7 L3/L5, v1.17, v1.22-v1.31; tolerances P2, P2a; gates P2, P2a.
Tests that must pass: none (no Bash); YAML valid; stubs importable. Attempt budget: one session.
Dependencies: P2-T1a, P2-T1b (uncommitted draft in the main checkout; keep it).
Out of scope: anything else; new OPEN items only if an addition is impossible as worded.
Report: final message -> orchestra/reports/P2-T1c-architect.md (section 8 template): changes with file:line, the
unset-config behaviour as written, the tracer-room note as written, inputs changed for the test-engineer.
