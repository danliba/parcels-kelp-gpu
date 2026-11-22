# P3-T1a — architect — Phase 3 contract part A (DRAFT, pending human checkpoint 1)
Cost: first session cut off by the usage limit (usage not returned); resume session 124,053 tokens, 52 tool uses.
Survey (Explore, PLAN step): 84,261 tokens.
Conductor checks: gpu/step/interfaces.py code unchanged by AST (docstrings only); gates.yaml and tolerances.yaml
parse; parcels.kelp.io.interfaces (11 names) and the four existing interface modules import. Expected tests-manifest
mismatch on MERGE_SPEC.md and gates.yaml (re-freeze after approval).

## Rows (MERGE_SPEC.md, new part "Contract v1 (Phase 3 rows)" at :1415)
- v1.32 open items :1437, OPEN-32..OPEN-39 :1445-1452.
- v1.33 Slots and releases (G3.1) :1454, SL1-SL12 :1468-1479 (SL8 = "no particle moves in memory" as a checkable
  rule); G3.1 tolerance proposals :1481-1491 (all abs 0, rel 0).
- v1.34 Checkpoint and restart (G3.3) :1493, CK1-CK13 :1509-1521 (CK13 = what bit-identical continuation compares);
  G3.3 tolerance proposals :1523-1530.
- v1.35 decided rules :1532: R30 (OPEN-30, step grid at setup) :1545, R31 (OPEN-31, non-finite start) :1546.
- v1.36 interfaces :1548: new src/parcels/kelp/io/interfaces.py (11 names, impl parcels.kelp.io._io);
  gpu/step/interfaces.py kelp_rk4_step docstring amended for R31.
- v1.37 memory policy :1566, MP1-MP6 :1579-1584, check.py evidence task E1-E6 :1585-1590; gates.yaml note :73-91 and
  top-level `suites` with heavy flags :112-135 (kelpstep heavy).
- Amended old rows (dated, reason, DRAFT): S2 :730, S12 :740, v1.13 bullet :839, v1.14 pointer :868, T4 :907,
  K3 (5a)/(8) :1140, K5 (0)/(3) :1142, U4 :1341.
- Part B marker :1592-1633. DECISIONS D-071 (pending).

## OPEN items (architect recommends (a) for all; rows written for (a))
- OPEN-32 release timing: (a) host release queue, one-day lookahead; (b) slot for every particle at setup/add; (c) lookahead 0.
- OPEN-33 CPU capacity: (a) PARCELS_KELP_CAPACITY else N at first execute; (b) fixed 2.5M; (c) run-config key.
- OPEN-34 lifetime: (a) none built in, user Delete kernel; (b) max-age config key.
- OPEN-35 "no particle moves" scope: (a) KELP SoA only; (b) Parcels' _data too.
- OPEN-36 checkpoint API: (a) write_checkpoint / resume_from_checkpoint between execute calls; (b) periodic inside execute; (c) from_particlefile.
- OPEN-37 checkpoint format: (a) one uncompressed .npz, atomic write; (b) Parquet/Arrow; (c) block inside the output file.
- OPEN-38 config on resume: (a) checkpoint's config, mesh checked by sha256 + node check; (b) re-resolve from env and compare.
- OPEN-39 Repeat/StopExecution/StopAllExecution: (a) Repeat stock per user kernel, 40 refused, 41 ends the call; (b) refuse 20 and 40; (c) 40 freezes until the next call.

## D-054 clarifications: none.
## Part B (P3-T1b): items (5)-(9) of the brief plus the deferred list in the marker (output row set per time for
SL7/SL10/CK13 (4); test names and gates for all SL/CK/R30/R31/MP/E rows; tolerances.yaml transcription; heavy flags;
K7 accessor pointer; D-072).
