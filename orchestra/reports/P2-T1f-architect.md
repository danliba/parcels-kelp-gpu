# P2-T1f Clarification pass after BUILD (D-054) — architect (opus, high)
Brief: briefs/P2-T1f-architect-build-clarifications.md · Main checkout · Commits: conductor
## Result
PASS — all 6 items pure clarifications, written (D-064); nothing for the human among them; two out-of-scope findings
for the human (OPEN-30, OPEN-31).
## What changed
- MERGE_SPEC.md: v1.12 new rule "Sticky failure_reason and the ALIVE invariant" (:732-745, header :696); v1.16
  "Collapsed bracket" (dt_to_next ignored when vel_next None, :879-883); v1.24 K4 non-finite -> -1 (:1101); K5 (3)
  time_dir +-1.0 else ValueError, RETIRED slots unchanged through every later step (:1102); K6 user kernels see ACTIVE
  slots (ALIVE/OUTSIDE), not PENDING/RETIRED (:1103); v1.30 U6 (:1302); notes :1086, :1154, :1292.
- src/parcels/gpu/step/interfaces.py docstrings (:28-33 log, :140-142, :163-168, :176-189); src/parcels/kelp/run/
  interfaces.py docstrings (:38-43 log, :93-96, :206, :363-369). Conductor: AST with docstrings stripped identical to
  HEAD for both files; both import from this checkout.
- DECISIONS D-064.
## Evidence (item 1)
ALIVE slot always has reason NONE at step start: release writes (NOT_RELEASED, NONE); activation changes status only;
step writes a reason only with OUTSIDE; no OUTSIDE -> ALIVE; user kernels never see codes; 51/60 reset touches only
data["state"]; derive_parcels_state refuses (ALIVE, non-zero). So "unconditional (KELP)" == "sticky".
## Contract issues (out of scope, for the human)
- OPEN-30: dt_to_next < dt (start off-snapshot or dt not dividing record spacing): KELP falls back to a steady step and
  warns; fork raises ValueError. Recommend: refuse at K3 setup.
- OPEN-31: NaN start positions from user writes go into KELP's search inside the step (undefined); U4 expects S2.
## Out of scope, noticed
No shell: conductor ran the import check.
Cost: 176,845 tokens, 83 tool uses, 543 s (opus, high).
