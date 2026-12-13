# P5X-T3b — architect: contract draft for the Wc gate and fixw as the required default (D-248, D-249, D-251)

This brief replaces P5X-T3. The earlier run stopped on a usage limit and wrote nothing. Do not use P5X-T3's goal list.

## Goal
Draft a contract amendment marked DRAFT for the human's approval, with exactly these four parts.

**1. The Wc gate.** With w_surface = fixw, the fork's W used in particle runs must
- be exactly 0 to round-off at the surface (k = 0) and at the seafloor (k = nlev) in every wet column, on every day;
- hold on CPU (the run path's record W) and on GPU (the array the device holds, copied back);
- equal the golden W_fixed (`/home/danliba/data/golden/p1/fixw/W_2013-10fc_peru.nc`, variable `W_fixed`, positive up;
  compared as −W_fixed against the fork's positive-down W, level k to level k).

The gate reports max |W_surface|, max |W_floor| and max |W − (−W_fixed)|, in m/s.

The 7 east-edge columns (j = 111..117, i = 371, derived-mesh indices) are a named, temporary exclusion "until the new
data". Name it, give its reason in one line (the rule-4 closed east face, P5X-PL1b) and say how it is removed later.

Propose:
- the gate id, kind (P or R), suite and test names, and which phase's gate set it belongs to;
- the tolerance as options with a recommendation. The human decides. Measured basis (P5X-PL1b, m/s):
  - fork vs W_fixed outside the 7 columns: monthly max 1.2e-10, per-day max 3.3e-10 at a standard point;
  - fixw surface and floor values: exactly 0;
  - CPU vs GPU: bit-identical.

**2. fixw as the required default for every non-parity run.** This covers production, Phase 6 and the Ichthyop
comparison. The resolver default is already fixw (`src/parcels/kelp/run/_run.py` l. 166-167). State how residual is
restricted to parity tests, with options and a recommendation (the human decides): for example a resolver refusal
unless an explicit parity flag is set, a parity-only config key, or a warning.

Existing benchmark results stay as recorded: they are a first view on uncorrected W, not official (D-250, D-251).
- No driver change and no re-run.
- Say in one line how the contract labels them.
- Benchmark rows that today mandate residual (CV3, v1.68, v1.73, G5.9) get a note to that effect only. Do not redesign
  the benchmarks.

**3. The parity exception.** Define "per-step parity test against uncorrected KELP" precisely: the number of steps,
the reference, and what bit-identity is required. Candidates from `orchestra/reports/P5X-A2-explore-wc-compliance.md`:
- G2.1 per_step, G4.1 per_step, the G2.3 one-step check (`test_g23_run_config` l. 226), G3.2b nonfinite part 1;
- borderline: the 3-step edge tests (`test_g32b_edge_counts`, `test_g41_edge_codes`).

**4. The tests-and-fixtures table.** Cover every test and fixture that uses residual today (P5X-A2 "does not comply"
items 4-6 and the exception list), as a table with these columns:
- test or fixture;
- gate;
- steps / days;
- proposed action: (i) stays as a parity exception, (ii) switch to fixw, (iii) regenerate the fixture with fixw
  (oracle-keeper), or (iv) other, explained;
- owner (oracle-keeper / test-engineer);
- dependencies.

Tests that compare against KELP fixtures over many steps (F-M, the p0 KELP golden, F-B's KELP check) cannot get Wc from
KELP: the KELP driver correction is out of scope (D-251). Give options for them and recommend one.

Contract lines change only as far as parts 1-4 need. The lines that mandate residual are listed in P5X-A2 "contract
text in conflict":
- MERGE_SPEC l. 240, 1412, 1521 (W7), 1522 (W8), 2090, 2134, 2197 (C3), 2199 (C5), 3689 (CV3) and the rows listed
  there;
- gates.yaml l. 585, 661-662, 785-786, 1060.

Mark each one DRAFT with old → new. Do not silently edit approved text. Use the house style of v1.79 / v1.80.

**Units:** every W number in m/s only. No m/day and no percentages (D-248).

## Out of scope (do not draft)
- A KELP correction in our driver.
- Stock Parcels or WY GPU (comparison) reading W_fixed.
- Benchmark re-runs or driver changes.
- The rule-4 mesh fix.
- The Phase 6 biology contract.

Phase 6 notes already say that Ichthyop runs with W_fixed (`orchestra/PHASE6-NOTES.md` item 7); you may reference
that, nothing more.

## Files to read
- `orchestra/DECISIONS.md` D-242..D-251.
- `orchestra/reports/P5X-PL1b-integration-engineer.md`, `orchestra/reports/P5X-A2-explore-wc-compliance.md`,
  `orchestra/reports/P5X-A1-explore-w-provenance.md`.
- `orchestra/contracts/MERGE_SPEC.md`:
  - v1.5 W (l. 1498-1547);
  - section 3 rule 4 (l. 1222-1267);
  - v1.25 (l. 2182);
  - v1.26 (l. 2202);
  - v1.58 (l. 3390);
  - v1.67 (l. 3670);
  - v1.79 / v1.80 (style).
- `orchestra/contracts/gates.yaml`, `orchestra/contracts/tolerances.yaml`.
- Facts, read only: `src/parcels/gpu/_wfield.py` l. 197-284 and 407-447; `src/parcels/kelp/run/_run.py` l. 160-170
  and 509-525.

## Files you may write
- `orchestra/contracts/MERGE_SPEC.md`: a new section "Contract v1 amendment (P5X-T3b): the Wc gate and fixw as the
  required default (D-248, D-251)", marked DRAFT, plus DRAFT pointers at the conflicting lines.
- `orchestra/contracts/gates.yaml` and `orchestra/contracts/tolerances.yaml`: new DRAFT entries, with the tolerance as
  options or placeholders.
- `src/parcels/gpu/interfaces.py` only if a new public stub is strictly needed; prefer none.

## Tests that must pass
None. This is a contract draft. The conductor checks that the YAML parses and that only the contract files changed.

## Attempt budget
1 pass, plus 1 revision if the conductor's checks fail.

## Dependencies
main at 6276fa8c or later.

## Report
Final message: the ORCHESTRA section 8 report. Include:
- the change list (file, line, old → new);
- numbered open decisions for the human, each with options and your recommendation;
- the post-approval work list (test-engineer / oracle-keeper; dependencies).

The conductor saves it as `orchestra/reports/P5X-T3b-architect.md`.
