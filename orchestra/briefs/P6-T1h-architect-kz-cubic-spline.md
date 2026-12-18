# P6-T1h — architect: Kz interpolation setting "linear" | "cubic_spline" (D-277 item 1; targeted addition, not r3)

Read orchestra/briefs/_phase6.md first (guard rule, D-267 exception, D-273 M5 read exception, orchestra/bin/run).

## Goal
Add the human's targeted addition (orchestra/DECISIONS.md D-277 item 1) to the contract on top of P6-T1g (v1.97).
Mark it as a dated addition: "2026-12-17, P6-T1h, reason D-277".
1. **New run setting** (name it, e.g. `kz_interp`): "linear" (the current rule, default) | "cubic_spline"
   (Ichthyop's choice: Visser 1997 with a cubic-spline Kz, Lett et al. 2008).
   - Add it to the settings table with its Ichthyop-reproducing value ("cubic_spline").
   - With "linear", nothing changes (bitwise, with every existing test unchanged).
2. **Equation forms for "cubic_spline":**
   - the spline of the cleaned column profile at the W points (KZ3 / KZ4 cleaning first);
   - K and K' from the spline at the larva's depth and at Visser's offset position;
   - time interpolation between records as for "linear";
   - negative values after the spline set to 0 under the existing rule. State what K' is where that clamp acts.

   For bitwise CPU = GPU, follow the D-267 host-compute rule: spline coefficients are computed on the host per record
   and column and passed to both paths. Say which arrays the device gets and how many bytes or which memory.
   Where the papers do not fix a detail, put the options and your recommendation in the OPEN-P6 table. Do not decide
   them. Such details include end conditions (natural / not-a-knot / clamped) and the RW4 sub-step criterion under the
   spline (K'' from the spline or the discrete form).
3. **Tests (rows and gate entries only; texts, no new tolerance numbers):**
   - The well-mixed test runs with both options (D-277), so rw_well_mixed covers "linear" and "cubic_spline" under
     the same approved 0.07.
   - D-278 replaces P6-T1g's production-values question; there are no production values. The report-only entry
     becomes a sweep: the well-mixed test over a small set of (c_curv, c_jump, kz_substep_max) settings, for both Kz
     interpolation options, reporting the error for each setting. It never gates.
   - The sweep values are test settings, not production values. List them in tolerances.yaml or in the test, as the
     format allows.
   - If P6-T1g added an OPEN-P6 item asking for production values, close it per D-278: the human chooses them once the
     NEMO Kz file is in.
   - Add a host-coefficient check of the spline against a Python / SciPy reference on the synthetic profiles. Use an
     exact or rel tolerance only if an existing tolerance entry fits. Otherwise propose a new tolerance entry and mark
     it "pending the human".
   - Add a CPU = GPU bitwise check of the spline path in G6.5. The existing random-walk bitwise entry can be extended.
   - Say whether F-KZ needs anything new (it should not: the spline reads the same files).
4. Interface stubs: add the setting to the config docstrings and the BiologyConstants / launch structure where the
   existing Kz settings appear (src/parcels/gpu/bio/interfaces.py, src/parcels/gpu/cuda/bio/interfaces.py). Change
   docstrings and constants only, plus the new field. No behaviour.
5. Record in the Ichthyop comparison rows (I1 / VG area) the D-277 item 2 setup, as a plan only:
   - RK4 main run plus one Euler run, report-only;
   - mixing off, then mixing on with the same Kz and cubic_spline;
   - horizontal dispersion off, with Peliz 2007 as a later option;
   - the structural-differences list in the report;
   - "check which scheme the installed 3.4.2 configuration uses", as a step of the I1 task.

## Files to read
- orchestra/DECISIONS.md D-276 and D-277.
- MERGE_SPEC.md Phase 6 part: KZ1-KZ5, RW1-RW7, the settings table, the OPEN-P6 table, VG4, G6.4, G6.5, the I1 /
  Ichthyop rows, and the P6-T1g changes.
- tolerances.yaml / gates.yaml group P6.
- The two interface stubs above.

## Files you may write
- orchestra/contracts/MERGE_SPEC.md (Phase 6 part + change log; v1.98).
- orchestra/contracts/gates.yaml and tolerances.yaml (group P6 + header comments).
- The two bio interface stubs (docstrings, constants, the new field).
- orchestra/drafts/ORCHESTRA-phase6-section.md is NOT to be written. It is now inside ORCHESTRA.md (human-only). If a
  sentence there becomes wrong, give the exact old -> new text in your report for the human.

## Tests / budget / dependencies / out of scope
- Tests: none run (the conductor runs the checks).
- Budget: 1 pass; report before you approach your turn limit.
- Dependencies: P6-T1g's v1.97 edits (in the working tree, possibly uncommitted).
- Out of scope:
  - changing any approved tolerance number;
  - the "linear" behaviour;
  - Ichthyop source code (clean-room);
  - running Ichthyop;
  - horizontal dispersion;
  - picking production values.

## Report path
Final message (the conductor saves it as orchestra/reports/P6-T1h-architect.md). It contains:
- each sentence and row changed or added;
- the new setting;
- the device arrays;
- new or pending tolerance entries;
- new OPEN-P6 items;
- any ORCHESTRA.md text the human must change.
