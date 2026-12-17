# P6-T1d — architect: apply the human's final OK on r2 (D-273) as targeted corrections (NOT r3)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule, its edit exception and the new READ exception).

## Goal
The human approved contract DRAFT r2 (D-273 M1) and answered the morning questions. Apply exactly these answers to the
Phase 6 part of the contract, as targeted corrections (D-273 says explicitly: not a third draft). Change nothing else.
1. **M1 approval.** Phase 6 rows, the P6 groups in gates.yaml and tolerances.yaml: "DRAFT r2 / pending the human's
   final OK" -> "approved 2026-12-17 (D-273)", in the style of earlier approvals (e.g. D-254 marks in WD1-WD7: keep a
   "was ..." trail where earlier rows did). OPEN-P6 table: mark 21 and 22 decided; 17 stays parked until BUILD task 6.
2. **M2 = OPEN-P6-21 T1'.** bio_temperature stored float32 (`float32(T)`, round to nearest), output only. Settle BO8,
   BS8 (4), BS10 (bytes per slot 139 B, B2 unchanged), MB3 (the one FK9 exception), TS5 (no second kernel), the test
   map / gates / tolerances entries that named T1 / T2 / T1'. Remove T1 / T2 alternatives from normative text (keep them
   only in the OPEN table).
3. **M3 = OPEN-P6-22.** Host staging bytes do NOT count against the 150 B device cap; they are recorded separately
   (stated in the test output and the G6.8 report; no B2 / AO3 amendment).
4. **M4 = TS2 / TS4 / G6.1, a HARD REQUIREMENT (human's words in D-273; P6-A1 option (b) as the base).**
   - Temperature uses only water cells. A land or fill value never enters any expression, at any weight.
   - Where some cells of a stencil are land, use only the water cells with their weights renormalized. Under the decided
     OPEN-P6-7 (a) the spatial stencil is the single T cell of the end element (no spatial interpolation) and TS3's time
     blend uses that same cell in both records; write the water-only / renormalization rule so it binds any stencil,
     including the time blend if a record's mask could ever differ, and state what that means concretely today.
     Add one line to your report: "Does the human's 'neighbours' wording intend to change OPEN-P6-7 (a) to a spatial
     interpolation?" as a CP2 question (do NOT change OPEN-P6-7 yourself).
   - Below the deepest water level of the column (z >= zw[nlev_e], thickened bottom cells, z = H_e), use that deepest
     water level's value (clip to nlev_e − 1).
   - If no water cell exists at all (dry element, nlev_e = 0, rule-4 ring / derived-land cells included): a failure
     state that is counted and reported (TS4's count; say where it is reported), never a land value; state the NaN
     bit pattern and that no file read happens (index −1 never used, P6-A1).
   - Record every place this differs from KELP's sample_field_nemo_cgrid (P6-A1: full-cell floor z = H, thickened bottom
     cells, below-floor points, dry elements, rule-4 cells), in the style of earlier recorded KELP differences.
   - G6.1: split as P6-A1 (b) describes: (i) bitwise vs KELP's F-T where KELP reads a water cell; (ii) bitwise vs an
     independent expression elsewhere; counts reported; tolerance numbers stay 0 / 0. ADD a test (the human's): larvae
     right next to the coast and right at / near the bottom (full-cell floor, inside thickened cells, z = H_e, edges and
     nodes of coastal elements), checking that no land value ever appears (define "land value" precisely: a NaN / fill /
     land marker read from the file, or any value from a land cell of the derived mask). Give the test id and file.
   - F-T rebuild spec in the fixture row: per-point class; "wet" defined by the element the search finds (not the
     designed group); edge / node depths limited to the shallowest neighbour; a coastal + bottom group sized for the new
     test; self-check texts that match the new TS2 / TS4 (P6-A1 lists the four stale ones).
5. **M6.** Q1 yes: the stock path refuses a config containing [biology]. Write how the stock path learns of the table
   such that biology-off runs still change nothing (BS14: a stock run without PARCELS_KELP_CONFIG, or with a config
   without [biology], must behave exactly as today, including when the variable is unset); if that is impossible,
   report it as a question instead of writing it. Q2: WB1 sits at the configuration check next to E-W1 (fix the row and
   its test idea so they agree). Q3: read_tsw annotation stays pending until B1 (as you proposed). Update the matching
   pending-amendment docstrings in src/parcels/kelp/run/interfaces.py (docstrings only, D-205; no bound object changes).
6. **M7.** BS14 / VG5a: fix the "only the production kernel" wording to match what a biology-off run launches today
   (P6-O2 report: _kelp_step_kernel, _w_record_kernel, _soa_scatter_kernel; the point is that no biology kernel or hook
   variant is launched). State that the status check covers every occupied (live) slot and excludes FREE slots only.
   Document the F-OFF starting set in VG5a / the fixture row: it must include coastal starts, starts that beach (state
   the configuration under which BEACHED occurs in a biology-off run; if the current default config cannot beach, say
   which setting the fixture uses), and edge-of-domain starts (leaving the domain), besides the W10 and F-E starts.
7. Change log: one new version line (v1.96) listing the items above with "D-273, targeted corrections, not r3".
   Update the stubs in src/parcels/gpu/bio/interfaces.py and src/parcels/gpu/cuda/bio/interfaces.py only where items
   2 and 4 change a type or a docstring (they must keep importing without numba.cuda / numba respectively).

## Files to read
orchestra/DECISIONS.md D-273 (last entry), D-271, D-270, D-205; orchestra/reports/P6-A1-architect.md (TS2 analysis),
P6-T1c-architect.md (Q1-Q3), P6-O2-oracle-keeper.md (F-OFF facts, open points), P6-T1b-architect.md;
orchestra/contracts/MERGE_SPEC.md Phase 6 part (~l. 5178 to the end: BS*, BC*, TS1-TS6 ~l. 5363-5368, BO8 ~5475, VG*,
VG5a ~5512, test map ~5520, OPEN-P6 table ~5590+, IF*), MB3, B2 / AO3 rows; gates.yaml and tolerances.yaml group P6;
src/parcels/kelp/run/interfaces.py; src/parcels/gpu/bio/interfaces.py; src/parcels/gpu/cuda/bio/interfaces.py.
KELP's rule (read only, oracle env): search for `sample_field_nemo_cgrid` (P6-A1 gives kelp/numerics/nemo_cgrid.py
l. 497-542).

## Files you may write
orchestra/contracts/MERGE_SPEC.md, orchestra/contracts/gates.yaml, orchestra/contracts/tolerances.yaml (Phase 6 parts and
the header change log only), src/parcels/kelp/run/interfaces.py (docstrings only), src/parcels/gpu/bio/interfaces.py,
src/parcels/gpu/cuda/bio/interfaces.py.

## Contract sections
Phase 6 part (v1.82-v1.95 + new v1.96). No other part. No tolerance NUMBER changes (reason texts may change, as P6-A1 (b)
says).

## Tests / budget / dependencies
None run by you (no shell). Conductor checks: `import parcels`, the two stub imports, a diff scope check, and the runloop
suite if run/interfaces.py changed · budget 1 · builds on main 6b8888cf (r2 + P6-T1c 50f3e785).

## Out of scope
Any change not traceable to a D-273 item; OPEN-P6-7 (park the question); Exp A/B (OPEN-P6-17); numbers; tests and
fixtures; ORCHESTRA.md and the drafts folder (the ORCHESTRA section is already approved text, unless an item above makes a
sentence in it false: then report the sentence, do not edit).

## Report path
Final message; conductor saves orchestra/reports/P6-T1d-architect.md: per item the rows changed, the KELP-difference list,
the new G6.1 test id, the F-T and F-OFF fixture specs (for the oracle-keeper brief), the CP2 questions, guard exceptions.
