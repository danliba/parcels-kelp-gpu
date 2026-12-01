# P5-T1b — architect — Phase 5 contract, restart from the committed contract (draft for the human)

**Status: READY once the working tree is clean (2026-12-01).** Base: main at 8d75188e or later (gate-P4, D-156).
The interrupted P5-T1 session's partial draft (MERGE_SPEC v1.67-v1.79 text, a tolerances.yaml header line) was
DISCARDED by the human's instruction (D-159) and is not in the files. Do not try to reconstruct it; write from the
committed contract (last block v1.66).
You work in the main checkout; you do not commit (the conductor does). This is a DRAFT for the human's approval
(ORCHESTRA section 10 item 1): mark every new row "proposed", and list open questions as OPEN-85 onward with options
and your recommendation; do not decide them.

**Goal.** All of orchestra/briefs/P5-T1-architect-contract.md ("Goal" items 0-7), with its D-158 addendum built
into item 0 from the start: benchmark case 2 = three release layouts (a) Peru release area, (b) uniform 3-D over the
whole wet domain, (c) coast band + open-boundary band with a GPU-vs-CPU per-id parity check over >= 10 days and the
land-hit / open-edge-exit / partial-bottom-cell counts. Each layout at 1M and 2M distinct starts, GPU and CPU, October
2013 month (M31).

**Order of work (write each part to the files before starting the next one, so an interruption keeps finished parts).**
1. MERGE_SPEC: open-items rows; item 0 (case 2, all three layouts, the baseline and gain-per-change rule); items 1-4
   (forcing window and wrap, G5.1-G5.3, the soak with G5.4, the G5.5 deferral OPEN).
2. tolerances.yaml and gates.yaml P5 blocks for what step 1 defined (copy the P4 / P4a structure; every entry
   "proposed 2026-12-01 (P5-T1b), pending human"; any reused P4 number copied with its source named).
3. MERGE_SPEC items 5-7 (backend interface, perf-work rules, audit carry-overs), then their YAML entries.
4. interfaces.py stubs (new stubs / signatures only, raising NotImplementedError); the test map / gate map / BUILD
   split block.
5. Your report.
If the session runs long, stop after a finished step and list the rest as a numbered "not done" list.

**Files to read.** Those listed in orchestra/briefs/P5-T1-architect-contract.md ("Files to read"), plus that brief
itself and DECISIONS D-158 and D-159.

**Files you may write.** orchestra/contracts/MERGE_SPEC.md (new version blocks v1.67+), orchestra/contracts/
tolerances.yaml (P5 block + changelog line), orchestra/contracts/gates.yaml (P5 block), new interfaces.py stubs for
Phase 5, nothing else. No tests, no implementation, no fixtures.

**Contract sections.** ORCHESTRA.md section 6 and the Phase 5 gate table; MERGE_SPEC M31, BR1-BR6, AS1-AS6, RT1-RT9,
RD1-RD5, SL / CK rows, v1.66 test map.
**Tests that must pass.** None (contract draft); both YAML files must parse (the conductor checks).
**Attempt budget.** One session (see "Order of work").
**Dependencies.** gate-P4 (D-156); D-157, D-158, D-159.
**Out of scope.** Changing any Phase 0-4 row, number or tolerance; implementation; tests; fixtures; deciding OPENs.
**Report.** Final message: rows added (ids), OPENs with options and recommendations, files changed, not done. Saved by
the conductor as orchestra/reports/P5-T1b-architect.md.

**Addendum (human, 2026-12-01, after P5-T1b was spawned).** The discarded P5-T1 draft is archived at
/home/danliba/parcels-gpu/orchestra/archive/P5-T1-partial-draft.diff (unapproved, unfinished). You MAY read it as a
reference for structure and wording only; write every row fresh against this brief and D-158. Nothing in it is
decided or carried over by reference.
