# P6-T1b — architect: Phase 6 contract r2 (apply the CP1 answers D-270) + interface stubs (except run/interfaces.py)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
Apply the human's CP1 answers (D-270, end of orchestra/DECISIONS.md) to your DRAFT r1 (MERGE_SPEC v1.82-v1.94,
gates.yaml / tolerances.yaml group P6, orchestra/drafts/ORCHESTRA-phase6-section.md, D-269). This is the LAST draft
for every item (2-draft cap, D-267): where an answer leaves a real choice, put it in your report as a question for the
human, do not decide it. Mark the part "DRAFT r2 (P6-T1b), CP1 answered (D-270), pending the human's final OK".
1. OPEN-P6 table: record each answer (1-16, 18 (a); 19 (b); 17 parked to BUILD task 6) and turn the rows that said
   "pending" into the chosen text. Remove options not chosen from rule text (one-line record kept), as v1.81 CL did.
2. F1: per-step replay is the CPU-vs-GPU rule; whole CPU vs GPU runs are compared statistically (state where: G6.8).
3. F2: BS4 states that the derived death time t_death = t_release + bio_age_steps·dt requires a fixed dt; say what
   happens if dt is not fixed (e.g. refusal at setup with a named error), as a form, no number.
4. F4: the three tolerances (sun_times abs 120 s; growth closed form rel 1e-12; rw_well_mixed rel 0.07 + the naive-scheme
   negative test) are approved; mark them approved in tolerances.yaml with "set before data (D-270): never changed to
   make a result pass".
5. F5 CONDITION: with biology off, every status code and every output stays exactly as now (KELP parity, existing gates
   untouched), incl. beaching (BEACHED 2 unused, no DEAD 5, no bio_* columns, schema unchanged). Write it as a rule and
   add a P gate test for it (biology off == current build: statuses, output files / schema, bitwise) in group P6, with
   tolerance abs 0. State that no existing gate, test or tolerance changes.
6. OPEN-P6-20: output must include stage, age, length and cause of death. Temperature at the particle: add it if it is
   cheap. Give its cost (bytes per slot, staging bytes, a kernel or an extra sampling pass, bitwise impact); if it is
   cheap by that account (fits the 150 B cap and keeps CPU = GPU bitwise), include it; if not, leave it out and give
   the reason and the cost for the human. Do not choose between two cheap ways yourself: list them.
7. ORCHESTRA draft: update the section text for the answers (OPEN-P6-1 settled; F5 condition; F4 "set before data").
   Keep the BEGIN / END markers and keep the word "DRAFT" out of the text between them. Also give the exact replacement
   text for the three other ORCHESTRA edits after the END marker, each as "OLD LINE:" (copied exactly from ORCHESTRA.md)
   and "NEW LINE(S):": (1) section 6 "Out of scope, listed explicitly: ..." line; (2) section 6 plan inconsistency 4;
   (3) one new sentence in section 9 "Worktrees and the environment", to go after the paragraph that starts
   "`orchestra/bin/run-oracle <cmd>`" (give the anchor paragraph's first line exactly).
8. D-269: add "answered by D-270" and the r2 changes (DECISIONS.md is append-only for you: add a dated note under D-269
   or a new entry D-271 PROPOSED; do not edit D-270).
9. Interface stubs for Phase 6 in the interfaces.py files that the contract rows name (e.g. src/parcels/gpu/cuda/,
   src/parcels/gpu/rng/, src/parcels/gpu/device/, src/parcels/kelp/io/, new biology module interfaces if the rows
   name one): typed signatures + docstrings citing the rows; bodies raise NotImplementedError (stub practice of earlier
   phases). NOT src/parcels/kelp/run/interfaces.py in this task (a suite is running on it; P6-T1c does it next).

## Files to read
orchestra/DECISIONS.md D-267, D-268, D-269, D-270 (end of file; large file, read by offset); orchestra/PHASE6-DECISIONS.md;
orchestra/reports/P6-T1-architect.md; your r1 text in MERGE_SPEC.md (Phase 6 part, after the v1.81 end marker),
gates.yaml and tolerances.yaml group P6; orchestra/drafts/ORCHESTRA-phase6-section.md; ORCHESTRA.md (section 6 l. ~160-192,
section 9 "Worktrees and the environment" l. ~372-380) for the exact old lines; the interfaces.py files you stub.

## Files you may write
orchestra/contracts/{MERGE_SPEC.md, gates.yaml, tolerances.yaml} (Phase 6 part / group P6 only; no approved row
touched); orchestra/drafts/ORCHESTRA-phase6-section.md; orchestra/DECISIONS.md (append only); src/**/interfaces.py
EXCEPT src/parcels/kelp/run/interfaces.py.

## Contract sections
MERGE_SPEC v1.82-v1.94 (Phase 6 part); existing rows only cited.

## Tests that must pass
None (contract + stubs). Conductor runs a YAML parse via the human (F3) and checks the stubs import.

## Attempt budget
One draft (r2 = final draft per item).

## Dependencies
main at 85afd74f + D-270 commit.

## Out of scope
src/parcels/kelp/run/interfaces.py (P6-T1c); ORCHESTRA.md itself; the insert script (conductor); tests; golden;
implementations; any biology parameter value; any existing approved row, gate or tolerance.

## Report path
Final message; conductor saves orchestra/reports/P6-T1b-architect.md. Include: per D-270 item, what changed (row ids);
the F5 rule and its gate test id; the temperature-output cost and outcome; the three ORCHESTRA OLD / NEW texts; the
stub list (file, names); any question left for the human; what P6-T1c must add to run/interfaces.py.
