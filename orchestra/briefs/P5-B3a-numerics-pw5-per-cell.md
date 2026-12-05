# P5-B3a — numerics-engineer — PW5 per-cell precomputation (first P5-B3 change; order PW5, PW9, PW6, PW4, PW7)

**Goal.** One result-neutral performance change (PW5, v1.76): cell-only quantities the step kernel now computes from mesh
statics by an expression E are precomputed once per cell on the device by the same E (same `_rn` / `_mathfn` calls, same
operation order, MM2) into a table that is read instead. Table value == in-kernel E bitwise at every cell. The table's
bytes are counted in the plan's statics (AS1, the ledger). NOT allowed (OPEN-93, MM6): any quantity evaluated at a
per-particle argument (cos of the particle's stage latitude, any interpolation weight) or any reordering of floating-point
operations. If no cell-only expression worth tabulating exists, say so with the list and stop (that is a valid result).
**Steps.**
1. List every cell-only expression in the fused step kernel and its device functions (expression, file:line, f64 ops per
   evaluation, evaluations per particle-step, inputs). G5.9 static count: n64 = 11,752 f64 instructions, not split.
2. Implement the tables for the expressions worth it, one commit on your branch (PW8 one change per commit). Build the
   table with a device kernel calling the very same device function / expression (not a copy), at plan / setup time,
   inside the ledger; no new host O(N) per-step work (SB1).
3. Provide a check function in src (e.g. in parcels.gpu.cuda._probes) that recomputes E inline at every cell on the device
   and returns the count of cells whose table value differs bitwise from it (for the contract test the conductor will
   have the test-engineer add; you do not write tests/). Run it on M31's mesh: report 0 or stop.
4. MM1-MM2 / FK9 / FK11: the fma-free scan twins and the production-IR fma check must still pass (P4 G4.3 scans).
**Files to read.** MERGE_SPEC v1.76 PW1-PW9, MM1-MM6, SB1, AS1, BC13; v1.78 P5-B3; orchestra/perf/P5-G5.9-profile.md;
src/parcels/gpu/cuda/_step.py, _kernels.py, _nemo.py, _mathfn.py, _rn.py, _ledger.py, _context.py, _probes.py,
src/parcels/gpu/step/, src/parcels/gpu/device/ (what you need).
**Files you may write.** src/parcels/gpu/ only (not interfaces.py). No tests/, bench/, contracts.
**Tests that must pass on your branch** (each through `orchestra/bin/run python tests/check.py suite <s> --task P5-B3a`,
add `--gpu` where the suite needs it; the suites take the GPU lock themselves, never wrap them in lock.py): gpu, stream
(all pass except the 14 G5.7 F-B skips), kelpstep, runloop, output, harness (harness: only the known P0 G0.1 timing
test may fail). In particular P5a G4.2b gpu_reference_identity (abs 0 per id vs F-G) and P4 G4.3 scans.
**Attempt budget.** 5 failing runs with the same signature. **Dependencies.** main 8afbc759 (src = 4e8eb57e, the BC8
baseline's parent for BC13). **Out of scope.** PW4, PW6, PW7, PW9; any tolerance, contract, test or bench change;
performance measurement (the perf-runner does BC13 / P5-P2).
**Rules.** One command per Bash call; Python only via orchestra/bin/run; never kill processes; a refused command: do
not rephrase or split, stop and report. Commit on your branch, no co-author trailers.
**Report.** Final message = section 8 report: branch, commit, the expression list (step 1) with what was tabulated,
table bytes, the check function's result, suite results with ids of any failure; saved by the conductor as
orchestra/reports/P5-B3a-numerics-engineer.md.

**Addendum 1 (conductor, 2026-12-05, after attempt 1's questions; attempt 1 made the step-1 list, no code).**
- Scope: tabulate #1-#4 of attempt 1's list (node sin/cos; element bounding box, polygon frame, barycentric
  denominators), as planned: `node_sc`, `elem_geom`, `elem_n`, built by `_nemo` kernels that call the moved lines as
  device functions, listed in `kernel_signatures()`, bytes under ledger tag "static", held outside `StepMesh.search`
  (FK5). #5 (face ratios, about 233-291 MB dense) is OUT of this change (memory against B5 and the 2M capacity; a later
  separate change if the human wants it). #6-#7 and the duplicate `_cap_extents` evaluation: out (reported only).
- The bitwise check: implement it as a src function `pw5_table_mismatches(...)` in parcels.gpu.cuda._probes returning
  a dict {table name: number of entries differing bitwise from the inline expression} for a given StepMesh / mesh; name
  its exact signature in your report. Do NOT add an env-var hook. A test-engineer writes the contract test calling it
  (P5-T4i) after your commit; you do not run GPU code outside the suites.
- Mesh stats (CPU only): allowed as you proposed: write the script with the Write tool into your scratchpad, then run it
  with orchestra/bin/run in a separate call. One command per Bash call always.
