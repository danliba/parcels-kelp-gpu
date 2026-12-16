# P5X-O1b attempt 1 — oracle-keeper: STOPPED before building (common-mode rule)
Brief: briefs/P5X-O1b-oracle-keeper-fixw-rebuild.md · Cost: 24,402 tokens, 10 tool uses, 35 s.
## Result
BLOCKED — nothing built or written. The agent's standing rule (run references only through run-oracle; stop on code
shared with the fork) conflicts with the brief: the four fixtures are fork-built by design (generators import
parcels.kelp.run / io, parcels.gpu.step.interfaces; F-G2 uses the gate-P4 tests' helpers). The `oracle` pixi
environment does not exist on the laptop (.pixi/envs/ has only default).
## Agent's question
(1) confirm fork-built fixtures stay allowed under the P5X-O1 exception, or (2) require an independent route.
Proposed independent checks: W surface / floor from the raw files + mesh mask with numpy (run-oracle); stock Parcels
subset vs F-C2 (needs the oracle env); mesh adapter vs raw mesh mask.
## Conductor
The approved contract already makes these fork-built regression references produced by the oracle-keeper: v1.81
TF9-TF14 (D-254, OPEN-125 (b)), F-B row / D-204 precedent; and the human instructed on 2026-12-16 (D-260) to rebuild
them with the oracle/p5x/ scripts. Re-run as attempt 2 citing these, common-mode risk recorded in each PROVENANCE as
in P5X-O1. The W surface / floor value comes from the build's own fixw field (fork code; same common-mode caveat).
