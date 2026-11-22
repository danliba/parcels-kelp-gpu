# P2-T1e F-E rules amendment (D-057, D-058) — architect (opus, high, maxTurns 80), main checkout
Write into the uncommitted approved Phase 2 contract (keep everything else). Change-log line "P2-T1e, reason D-057 /
D-058" in every file you edit.
1. MERGE_SPEC v1.28 F-E row (grep "| F-E |") and v1.12 S5 / S8 test-idea cells, tolerances P2.G2.2 status_mapping
   quantity/notes, gates.yaml G2.2 note where they state the rules:
   (a) S5 (D-057 (1)): start depths 0.25, 0.5, 0.9 x each column's |w[0]|·dt, in the N columns with the strongest upward
   w[0] (w[0] < 0, positive-down convention), excluding the test-crop artefact column (111, 371) and the other cells
   adjacent to the rule-4 land (state the exclusion rule precisely, e.g. i >= nx-2 near rule-4 rows, or by the R set of
   tolerances.yaml); choose N (e.g. 5) and say it; cases labelled by KELP's outcome; >= 1 S5 case ends at z == 0.0. The
   v1.12 S5 test idea "particle at 10 m with upward w" becomes "particle within one step of the surface with upward w".
   (b) S2/S3/S8 (D-057 (2)): an open edge with no outflow at a design depth is skipped at that depth and the skip is
   recorded in the fixture (state the field, e.g. info["skipped_edges"]); >= 1 S2 case per open edge still required.
   (c) S3 (D-058): add the candidate family that finds the natural case (orchestra/reports/P2-T2c-oracle-keeper.md):
   per open edge, where the first-stage velocity is outward, starts at 0.80..1.20 x dt·|normal velocity| from the edge
   in 0.01 steps, 5 along-edge positions per edge element, every wet level (mid-depth); cases labelled by KELP's
   outcome; >= 1 S3 overall unchanged; the fixture records the margins (k4 and end distance to the edge). Note R-009
   (knife-edge; Phase 4) and that D-057 (3) (synthetic S3) is the fallback if a later data set has none. The fixture may
   keep only a bounded subset of sweep candidates (all (3, 2), and a stated sample of (3, 1) and ALIVE) — state the rule.
2. Clarifications (D-054) from orchestra/reports/P2-T2b-oracle-keeper.md "Observations": v1.28 text that says glamf is
   float32 -> the derived mesh stores float64 (value exact); v1.16 payload paragraph: on a backward query exactly on a
   snapshot KELP's bracket is [t_k-1, t_k] with alpha = 1, so idx_vel = idx_vel_next = idx_a and the step velocity is
   record idx_b: the fork derives alpha and idx_b from its own bracket (T2), not from the two stored indices. List each as
   "clarification (D-054)".
Rules: no change to any number, tolerance, metric, horizon, test path, gate membership, suite, signature or binding name
list; the case-count rule ">= 1 per row" stays. If anything else would have to change, stop and report. Do not edit
DECISIONS.md.
Files to read: orchestra/DECISIONS.md D-056..D-058; orchestra/reports/P2-T2b-oracle-keeper.md, P2-T2c-oracle-keeper.md;
MERGE_SPEC v1.12 (S2-S8 rows), v1.16 payload paragraph, v1.28 (F-E row and "Mesh setup and start states");
tolerances.yaml P2.G2.2 status_mapping; gates.yaml G2.2; tolerances.yaml header (R set definition).
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}.
Tests that must pass: none (no Bash); YAML valid. Attempt budget: one session. Dependencies: P2-T1d.
Report: final message -> orchestra/reports/P2-T1e-architect.md (section 8 template): changes with file:line, the S5
exclusion rule and N as written, the skip field, the S3 candidate rule and subset rule, clarifications listed, inputs
changed for the oracle-keeper (F-E script) and the test-engineer.
