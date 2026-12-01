# P5-T1b — architect — Phase 5 contract draft

Cost: 198,745 tokens, 132 tool uses, 1,459 s (architect, opus, high).

## Result
All five steps of the brief's order of work written; DRAFT, every new row "proposed 2026-12-01 (P5-T1b), pending
human". Not committed (unapproved contract). Snapshot: orchestra/archive/P5-T1b-draft.diff + P5-T1b-stubs/.
Conductor checks: tolerances.yaml and gates.yaml parse (groups P5, P5a present; gates `suites.stream` added); both new
stubs parse. Only header comment lines of the YAML files were replaced (extended); no Phase 0-4 entry changed.

## What changed
- MERGE_SPEC.md: "Contract v1 (Phase 5 rows)", v1.67-v1.78 (+434 lines), status sentence, change-log entry.
- tolerances.yaml: P5 and P5a groups; gates.yaml: P5, P5a, `stream` suite (heavy).
- New stubs: src/parcels/gpu/backend/interfaces.py (GridBackend, resolve_grid_backend, grid_backend_names),
  src/parcels/gpu/stream/interfaces.py (resolve_output_mode, OutputStats, kelp_output_stats, ForcingFileId,
  forcing_file_identity; OUTPUT_MODE_ENV, STAGING_BUFFERS).
- DECISIONS.md: D-160 (architect, pending human).

## Rows added
v1.67 PI3, PI5, CV1-CV13, MM1-MM6, OPEN-85..96; v1.68 BC1-BC13 (three layouts, BC8 baseline, BC11 layout-(c) parity
gate, BC13 gain rule: 5 interleaved repeats, 2 % noise floor); v1.69 FW1-FW7 (wrap 30 -> 0, period 2,678,400 s);
v1.70 RW1-RW4; v1.71 DW1-DW4; v1.72 AO1-AO8; v1.73 SK1-SK9; v1.74 SN1-SN2; v1.75 GB1-GB7; v1.76 PW1-PW8;
v1.77 AC1-AC12; v1.78 interfaces, fixtures F-W / F-B / F-G, test map, gate map, BUILD split.
Gates P5: G5.1, G5.3, G5.4, G5.7 (P, stream, gpu); G5.2, G5.6, G5.8, G5.9 (R). G5.5 not listed (deferred).
Gates P5a: G0.1d, G2.1c, G3.2d, G3.3b (cpu); G4.2b, G4.3a, G4.4a (gpu, stream); G4.2c (R).

## OPENs (architect's recommendation)
OPEN-85 baseline (c) layout (a) judges, (b) reported at 1M; OPEN-86 contenders (a) KELP all cores, layout (a), 1M;
OPEN-87 layout-(c) parity (c) P gate G5.7 at 100k x 10 d vs F-B + R report; OPEN-88 (a) 100-day soak replaces the
223-day proxy, G5.5 deferred; OPEN-89 (a) Parquet; OPEN-90 (a) G5.4 own 32-day P run, soak = report; OPEN-91 (c) host
staging first; OPEN-92 (a) indirection, device functions into parcels.gpu.cuda._nemo; OPEN-93 (a) no per-cell cos in
P5; OPEN-94 (a) int32 sort key, BH7 staging 68 -> 60 B; OPEN-95 (a) n_bit_identical report only; OPEN-96 (a) full-file
sha256 cached per process.

## Not done / points for the conductor
1. YAML parse (done by the conductor: OK).
2. P5-O1 gives the oracle-keeper its first GPU task (F-G at gate-P4): brief must say so; F-G before any P5 merge.
3. Approved OPEN-88/94/96 or AO2 extend v1.20 item 3, v1.62 BH7, v1.34 CK9/CK11, v1.25 C6 (not edited).
4. BC12 / SK9 disk and duration estimates need the perf-runner precheck; the 2 % noise floor is not measured.

## Conductor notes
- Untracked LICENSES/KELP-BSD-3-Clause.txt appeared at 08:51 during this run: RESOLVED, from the human's GitHub push
  session (159d381a), not this agent. Original note: not in the brief's write list and not in
  the report. Origin to confirm (P5-T1c asked); not committed, not removed.
- Comparison with the archived P5-T1 draft: see P5-T1c brief.
