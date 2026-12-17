# P6-T1d2 — architect: finish P6-T1d (same targeted correction, D-273; not a new draft)

Read orchestra/briefs/_phase6.md first, then orchestra/briefs/P6-T1d-architect-cp1-final-corrections.md (the task).
P6-T1d stopped at its 120-turn limit without a report. Its edits are UNCOMMITTED in the working tree (`git diff` is
the record; you cannot run git, so read the files): MERGE_SPEC.md v1.96 change log (~l. 1331) and the Phase 6 part
(status paragraph, KD1-KD5, VG1a, IF3, the per-item coverage table near the end of the Phase 6 part ~l. 5750),
gates.yaml and tolerances.yaml group P6, src/parcels/kelp/run/interfaces.py docstrings (M6).

## What is left (conductor's check)
1. Stubs NOT yet changed although v1.96 / IF3 say they were: src/parcels/gpu/bio/interfaces.py (bio_temperature float32
   only: BiologySoA, allocate_biology_soa's temperature_dtype, settings `temperature_way` and the module text that still
   name OPEN-P6-21 as open / T1 / T2) and src/parcels/gpu/cuda/bio/interfaces.py (DeviceBiology bio_temperature float32;
   remove `sample_temperature_output` and its `_CONTRACT_NAMES` entry; module comment). Also any TS2 / TS4 docstring in
   the stubs that states the old rule (water-only rule, dry -> counted failure, no read). Both must keep importing
   without numba.cuda / numba respectively; no stub body other than `raise NotImplementedError`.
2. Read your v1.96 coverage table against D-273 M1-M7 and the P6-T1d brief items 1-7: finish anything missing (e.g. the
   CP2 question on OPEN-P6-7 written in TS2; F-OFF starting set in VG5a; WB1 next to E-W1 with a matching test idea;
   no T1 / T2 left in normative text; no "pending the human's final OK" left as a live mark). Do not redo done work.
3. Return the full P6-T1d report (the brief's report path), covering P6-T1d's work and yours.

## Files you may write
The P6-T1d set: orchestra/contracts/{MERGE_SPEC.md, gates.yaml, tolerances.yaml} (Phase 6 parts and the header change log
only), src/parcels/kelp/run/interfaces.py (docstrings only), src/parcels/gpu/bio/interfaces.py,
src/parcels/gpu/cuda/bio/interfaces.py. Do NOT touch tests/ (a test-engineer is writing tests/contract/bio/ in parallel).

## Budget / dependencies / out of scope
Budget 1; keep it short (you have a turn limit: do item 1 first, then 2, then the report). Builds on the uncommitted P6-T1d
tree on main 81056b9b. Out of scope: as P6-T1d; no tolerance numbers; OPEN-P6-7 and OPEN-P6-17 stay as they are.

## Report path
Final message; the conductor saves orchestra/reports/P6-T1d-architect.md.
