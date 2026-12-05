# P5-T1u — architect — record D-202: BL1-BL11, PW10, P5b and G4.4b approved

**Goal.** Text only, per D-202 (orchestra/DECISIONS.md): change the status of MERGE_SPEC v1.79 BL1-BL11, PW10, the
OPEN-110..OPEN-115 resolutions (each "decided (a), D-202") and tolerances.yaml / gates.yaml group P5b from "proposed,
pending human (D-199)" to "contract v1, approved 2026-12-05 (D-202)"; write the "On approval" dated notes into the
approved rows SL1 / OPEN-34 (a), SL7, HD2 (sync point (vii)), SB1 (ii) exactly as v1.79's list says (dated notes, the
old text kept as "was"); put P5b into the phase gate rule as OPEN-113 (a) says (the Phase 5 head rule: which `check.py
gates` sets run; say where); record the order PW5 (merged c24cfb8c), PW10, built-in lifetime, PW9, PW6, PW4, PW7 in
v1.78 P5-B3; P5a G4.4b: mark "approved 2026-12-05 (D-201, D-202)". Note in v1.78's BUILD split: built-in lifetime =
integration-engineer (OPEN-113 (a)); PW10 = numerics-engineer on opus (D-198, P5-B3). No number, tolerance or kind
changes beyond the status text. YAML parseable.
**Read.** MERGE_SPEC v1.79 section "Contract v1 proposal (P5-T1s)" and its "On approval" list, SL1, SL7, HD2, SB1,
v1.78 P5-B3 / gate map; gates.yaml / tolerances.yaml P5b, P5a G4.4b; DECISIONS D-199..D-202.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml.
**Attempt budget.** 1. **Report.** Final message = section 8 report (every changed row; the gate rule text); saved as
orchestra/reports/P5-T1u-architect.md.
