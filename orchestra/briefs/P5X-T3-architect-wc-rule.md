# P5X-T3 — architect: contract proposal for the Wc rule (D-248, D-249)

## Goal
Draft a contract amendment (DRAFT, for the human's approval) that makes D-248 and D-249 concrete:
1. **New gate (Wc gate).** With w_surface = fixw, the fork's W used in particle runs must
   - be exactly 0 to round-off at the surface (k = 0) and at the seafloor (k = nlev) in every wet column, on every
     day;
   - hold on CPU (the run path's record W) and on GPU (the array the device holds, copied back);
   - equal the golden W_fixed (`/home/danliba/data/golden/p1/fixw/W_2013-10fc_peru.nc`, sign flipped to positive
     down).

   The gate reports max |W_surface| and max |W - W_fixed| in m/s. Exclude the 7 known east-edge columns
   (j = 111..117, i = 371, derived-mesh indices) "until the new data", and state this as a named, temporary exclusion.
   - Propose the gate id, kind (P or R), suite and test names.
   - Propose the tolerance numbers ("to round-off") and their basis. Measured basis (P5X-PL1b):
     - fork vs W_fixed outside the 7 columns: monthly max 1.2e-10 m/s, daily maximum 3.3e-10 m/s at a standard point;
     - fixw surface and floor values: exactly 0;
     - CPU vs GPU: bit-identical.

   Tolerances are the human's decision: give options, do not pick one silently.
2. **fixw default and required.** fixw becomes the default, and it is required for every non-parity run: production,
   Phase 6, the Ichthyop comparison and the benchmarks.
   - State how this is enforced. Options include a resolver refusal for residual outside parity tests, an explicit
     parity flag, or a run-time warning.
   - Give the options and a recommendation; the human decides.
3. **KELP in benchmarks.** KELP is not non-divergent at the surface (PL-1 residual), so in benchmarks our driver applies
   the notebook correction to KELP's W after KELP's reader computes it, giving Wc. Specify:
   - where the driver hooks in (KELP's reader `kelp/readers/nemo/reader.py` l. 743 always calls
     `nemo_cgrid_w_from_continuity`; KELP has no correction option);
   - the exact correction (the same formula as `surface_fix`: H = the true floor, d per W6);
   - how the driver proves it applied the correction (a recorded check per run).

   No change to KELP itself.
4. **Stock Parcels and WY GPU (comparison) read W_fixed** instead of the raw vovecrtz. Specify:
   - the file, the variable `W_fixed` and the sign;
   - the NaN handling (NaN at land and below the floor);
   - the driver option;
   - what the driver records.
5. **Benchmarks re-run with Wc for all codes.** State which benchmark rows (case 1 G4.6, case 2 G5.6, soak G5.8, G5.9,
   G4.7) change their W configuration, and what each run records (the W setting in the JSON).
6. **Exception.** Per-step parity tests against uncorrected KELP stay allowed. Define "per-step" precisely, using the
   list in `orchestra/reports/P5X-A2-explore-wc-compliance.md`:
   - candidates: G2.1 per_step, G4.1 per_step, G2.3 l. 226, G3.2b nonfinite;
   - borderline: the 3-step edge tests.

   For every other test or fixture that uses residual (P5X-A2 lists: does-not-comply items 4-6), propose what happens:
   - regenerate the fixture with Wc (oracle-keeper);
   - switch the test to fixw;
   - or classify it as an exception (needs the human's approval).

   Present this as a table: test or fixture → proposed action → who does it.
7. **Rewrite every contract line that mandates residual** (P5X-A2 "contract text in conflict"):
   - MERGE_SPEC l. 240, 1412, 1521 (W7), 1522 (W8), 2090, 2134, 2197 (C3), 2199 (C5), 3689 (CV3), and the rows listed
     there;
   - gates.yaml l. 585, 661-662, 785-786, 1060.

   Show each change as a DRAFT amendment; do not silently edit approved text. Follow the house style used for earlier
   amendments (e.g. v1.79, v1.80).

**Units:** every W number in m/s only; no m/day and no percentages (D-248).

## Files to read
- `orchestra/DECISIONS.md` D-242..D-249.
- Reports:
  - `orchestra/reports/P5X-PL1-integration-engineer.md`;
  - `orchestra/reports/P5X-PL1b-integration-engineer.md`;
  - `orchestra/reports/P5X-A1-explore-w-provenance.md`;
  - `orchestra/reports/P5X-A2-explore-wc-compliance.md`.
- `orchestra/contracts/MERGE_SPEC.md`:
  - v1.5 W (l. 1498-1547);
  - section 3 box rule and rule 4 (l. 1222-1267);
  - section 5 Fix_W conflicts (l. 1323);
  - v1.25 run config (l. 2182);
  - v1.26 forcing / W reader (l. 2202);
  - v1.58 (l. 3390);
  - v1.61 (l. 3437);
  - v1.62 room for Phase 6 (l. 3454);
  - v1.67 (l. 3670, CV3);
  - v1.68 (case 2);
  - v1.73 (soak);
  - v1.79 / v1.80 (amendment style).
- `orchestra/contracts/gates.yaml` and `orchestra/contracts/tolerances.yaml`.
- Read only, for facts:
  - `src/parcels/gpu/_wfield.py` (l. 197-284, 407-447);
  - `src/parcels/kelp/run/_run.py` (l. 160-170, 509-525);
  - `bench/case2.py`, `bench/worker.py`;
  - the golden PROVENANCE files in `/home/danliba/data/golden/p1/fixw/`.

## Files you may write
- `orchestra/contracts/MERGE_SPEC.md`: a new section "Contract v1 amendment (P5X-T3): the Wc rule (D-248, D-249)",
  marked DRAFT, plus DRAFT markers at the conflicting lines that point to it.
- `orchestra/contracts/gates.yaml` and `orchestra/contracts/tolerances.yaml`: new entries marked DRAFT, with the
  tolerance as options or placeholders until the human picks.
- `src/parcels/gpu/interfaces.py` only if a new public stub is strictly needed. Say why; prefer none.

## Contract sections
v1.5 W (W1-W11), C3 / C5 (v1.25), CV3 (v1.67), v1.58, v1.61, v1.68, v1.73, gates.yaml headers for P2, P3, P4 and P5.

## Tests that must pass
None. This is a contract draft. The conductor checks that YAML parses and that the manifests are unchanged except
for the contract files.

## Attempt budget
1 pass, plus 1 revision if the conductor's checks fail.

## Dependencies
main at 5dd0ddc8.

## Out of scope
- Choosing tolerances or enforcement options for the human.
- Editing tests, fixtures, golden data, bench or src code.
- The 7-column cause (rule-4 mesh) beyond naming the exclusion.
- Phase 6 biology contract.

## Report
Final message: the ORCHESTRA section 8 report. Include:
- the list of every contract change (file, line, old → new, DRAFT);
- the open decisions for the human, numbered, each with options and your recommendation;
- the work list after approval (oracle-keeper / test-engineer / integration-engineer / perf-runner) with dependencies.

The conductor saves it as `orchestra/reports/P5X-T3-architect.md`.

## Addendum 1 (D-250, human, 2026-12-13)
SKIP parts 3, 4 and 5: no KELP driver correction, no stock / WY W_fixed option, no benchmark re-runs (the benchmarks are a first view, not official). Keep parts 1, 2, 6 and 7. In part 7, benchmark rows (CV3, v1.68 case 2, v1.73 soak) keep their current W setting with a note that benchmark results are a first view on uncorrected W (D-250), not an exception to the particle-run rule for production / Phase 6.

## Addendum 2 (human, 2026-12-13; supersedes the goal list and addendum 1)
Scope is ONLY:
(a) the Wc gate (item 1), keeping the 7 east-edge columns (j 111-117, i 371) as a named, temporary exclusion until the new data;
(b) fixw as the required default for every non-parity run (item 2);
(c) the parity-exception definition and the tests-and-fixtures table (item 6).
Contract lines (item 7) change only as far as (a)-(c) need. DROPPED: KELP driver correction (item 3), stock / WY reading W_fixed (item 4), benchmark re-runs (item 5); the existing benchmark results stay as a first view on uncorrected W, not official, with no driver change. A revision pass removes anything outside (a)-(c) from the draft.

**SUPERSEDED** by orchestra/briefs/P5X-T3b-architect-wc-gate-fixw-default.md (D-251). The P5X-T3 run stopped on a usage limit at about 23:00 and wrote nothing (no contract file changed).
