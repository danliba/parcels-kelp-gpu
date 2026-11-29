# P4-T1c Phase 4 contract: fold in the human's approval — architect (opus, high), main checkout

**Goal.** The human approved the Phase 4 contract draft (P4-T1a part A, P4-T1b part B) at checkpoint 1:
orchestra/DECISIONS.md D-104 (read it first). Make the draft the approved contract. Text only: mark approval,
resolve the conditional wording, fill the OPEN resolution cells. No rule, number or name changes.

Edits:
1. Every Phase 4 draft mark written by P4-T1a / P4-T1b / P4-T1a-resume ("DRAFT, pending human (checkpoint 1, Phase 4)",
   "(draft)", "(draft; ...)", "pending human" in the v1.46 / v1.57 OPEN tables and the v1.56 status cells, the D-099 /
   D-100 references) in the files below becomes "contract v1, approved 2026-11-29 (D-104)". Leave earlier phases'
   historical wording alone (only marks belonging to v1.46-v1.66, the P4 / P4a YAML groups, suites.gpu, the
   2026-11-29 dated amendments, and the three new stub files plus the 2026-11-29 docstring edits in existing stubs).
2. v1.46 and v1.57 OPEN tables: resolution cell of OPEN-49..58 and OPEN-61..66 -> "decided (a), human 2026-11-29
   (D-104)". OPEN-59 / OPEN-60 cells stay as they are (already decided).
3. Conditional gates: OPEN-57 (a) and OPEN-58 (a) are approved, so G3.3a and G0.1c EXIST. Remove the "CONDITIONAL on
   ... / Deleted if the human does not approve ..." wording in gates.yaml (group P4a and its header comment, about
   lines 99-100 and 737-822) and tolerances.yaml (about lines 155, 2820, 2979-3014), and the matching "if approved" /
   "only if" wording in MERGE_SPEC (v1.63-v1.66, the gate map, the P4-T3 BUILD-split line). Do not change their
   membership, test paths, kinds, suites or thresholds.
4. D-100's four items as decided (D-104 (1)-(4)): state each as settled where the text still asks the human
   (test_g21b_parallel_allowlist.py as the NEW P4a file, test_g21a_math_mode.py not edited; OPEN-62 (a)'s reading of
   B2's category lines; G3.3a / G0.1c present; A7-1 canonical + scratch mode in tests/check.py only).
5. v1.58 CR4: keep it as drafted. Only if the text is not already explicit, add one sentence: a code flip with
   separation <= 1e-6 m goes to the human; there is no automatic exemption (D-104). No number changes.
6. Change-log line "P4-T1c, reason D-104" in MERGE_SPEC's change log and in the header comment of each YAML file you
   edit.

**Files to read.** orchestra/DECISIONS.md D-099, D-100, D-101, D-103, D-104 (end of file);
orchestra/reports/P4-T1a-architect.md, P4-T1b-architect.md; the files below (grep "pending human", "DRAFT",
"draft", "CONDITIONAL", "if approved").

**Files you may write.** /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md, .../gates.yaml,
.../tolerances.yaml; /home/danliba/parcels-gpu/src/parcels/gpu/cuda/interfaces.py, src/parcels/gpu/device/interfaces.py,
src/parcels/gpu/rng/interfaces.py (docstring / comment text only). Do NOT edit DECISIONS.md, STATUS.md or tests/.

**Contract sections.** MERGE_SPEC "Contract v1 (Phase 4 rows)" part A v1.46-v1.56 and part B v1.57-v1.66, plus the
dated 2026-11-29 amendments (v1.17, v1.19, v1.24 K3, v1.27, v1.33 SL5, v1.34 CK12, v1.37 MP1, v1.45 PA1); gates.yaml
suites.gpu, P4, P4a, the P3a G2.1a note; tolerances.yaml P4, P4a.

**Tests that must pass.** None run (no Bash). Both YAML files must stay valid YAML; stub files must stay importable
pure Python with stub bodies (the conductor checks by parse, AST and import). No signature, name list, number, abs,
rel, metric, horizon, subset, gate, kind, suite, suite flag, gpu flag, report path or test path may change.

**Attempt budget.** One session (maxTurns 120). Work file by file; write the report before you run low.

**Dependencies.** P4-T1a, P4-T1a-resume, P4-T1b (uncommitted draft in the main checkout; keep it).

**Out of scope.** Any rule change; new OPEN items (if an edit is impossible as worded, stop and report it); earlier
phases' text; tests.

**Report.** Final message (ORCHESTRA section 8 template), saved by the conductor to
orchestra/reports/P4-T1c-architect.md: per file, the number of marks changed and the line ranges; the conditional-gate
wording removed (file:line); anything left "pending" and why; inputs changed for the test-engineer (expected: none).
