# P5-T1 — architect — Phase 5 contract: streaming, output, soak, realistic benchmark (draft for the human)

**Status: READY (2026-12-01).** Base: main after gate-P4 (D-156). Phase 5 PLAN started by the human (D-157).
You work in the main checkout; you do not commit (the conductor does). This is a DRAFT for the human's approval
(ORCHESTRA section 10 item 1): mark every new row "proposed", and list open questions as OPEN-85 onward with options
and your recommendation; do not decide them.

**Goal.** Extend the contract for Phase 5 (ORCHESTRA.md "Phase 5 — Streaming and output", G5.1-G5.5) with the human's
design inputs, in this priority order:
0. FIRST (D-157): benchmark case 2, a realistic release: distinct positions spread over the Peru release area (the
   D-021 eligible cells; e.g. 1M and 2M distinct starts), October 2013 month (M31: records 0-30), measured on GPU
   (fork_gpu) and CPU (fork_cpu) — and say whether KELP / stock are included (recommend). Define: how starts are drawn
   (seeded, reproducible, distinct, inside the release area; depth rule), duration (<= 30 days, M31), output cadence,
   which fields are reported (BR3 / BR4 style, plus driver / GPU name: audit I9-1, cold-cache JIT and startup: I8-2), and
   that it is THE baseline every Phase 5 performance change is judged against (a report gate, with a rule for "gain per
   change": same machine, same case, repeat count / noise band).
1. Forcing: only the existing October 2013 month (~/data/raw, 31 days); no new download in Phase 5. G5.5 (223-day
   season, ~24 GB new data) therefore cannot run in Phase 5: propose its deferral (ORCHESTRA allows deferral to Phase 8
   by a recorded decision) as an OPEN for the human.
2. Peak counts via the daily release rate within 30 days (~70k / day for the 2M peak), not longer runs.
3. One ~100-simulated-day soak on cyclically looped October forcing (record index wraps 31 -> 0): steady-state release
   and retirement churn (slot reuse, RETIRED -> FREE), host and device memory stability (no growth), restarts part-way
   incl. across the wrap. Relate it to G5.4 (30-day looped run) — G5.4 may become part of the soak. Gate vs report:
   memory drift threshold, restart bit identity, leaked slots; output disk estimate before running.
4. G5.1 ring load / evict and time interpolation across day boundaries (incl. the wrap); G5.2 GPU never waits on disk
   (profile; PrefetchStats); G5.3 async output, readable by stock Parcels tooling (the fork writes Parquet, ORCHESTRA says
   zarr: resolve as an OPEN).
5. Grid backend interface: all grid-specific code (mesh, element search, interpolation, vertical coordinate, reader)
   behind one backend interface so a second backend (FESOM2, after Phase 6) can be added without touching the run loop,
   storage, RNG or front end. Specify the interface (interfaces.py stub), what moves behind it (the reading note in STATUS
   lists the NEMO-specific parts), and that the move keeps G4.1 / G3 results bit-identical.
6. GPU performance work (target 2-3x over P4-P1's ~175 ns / particle-step at 1M), judged on benchmark case 2: profiling
   first (Nsight Compute under WSL2 if it works, else controlled timing; a report before code changes), cell sorting
   (per-id results identical: output order, per-id RNG draws, restarts), per-cell host precomputation (only quantities
   that depend on the cell alone; anything that changes per-particle values, e.g. cos of the particle's latitude, is an
   OPEN because it touches G4.1 parity and OPEN-84), launch configuration / occupancy. Every accepted change keeps G4.1
   parity as gated now and is re-benchmarked at 100k, 1M, 2M.
7. Audit carry-overs from P4-AUDIT.md (issue table) as rows or test requirements: I1-1 (fastmath kernel-option check),
   I1-2 (gate n_bit_identical? OPEN), I2-2 (reset hook only on the close path + test), I2-3 (one shuffled-order gpu run),
   I3-1 (stock-path row-group test, D-156), I4-1 (stub-run post-freeze changes), I5-2 (scan: device allocations only via
   the ledger), I7-1 (xfail must not count as pass), I8-3 (BH6 / BH7 / SB1 in stress reports), I9-1 (driver / GPU in
   results records), I10-3 (wyatt_gpu worker environment isolation).

**Files to read.**
- ORCHESTRA.md: Phase 5 gate table (grep -n "Phase 5 — Streaming"), the Benchmark section after it, section 10.
- orchestra/STATUS.md: "Phase 5 design input list" (from line ~1294 to the end of the file's Phase 5 notes, incl. item 6
  and the conductor notes).
- orchestra/reports/PHASE-P4.md; orchestra/reports/P4-AUDIT.md (issue table and item 9 Phase 5 notes).
- orchestra/DECISIONS.md: D-002, D-021, D-147, D-152, D-156, D-157 (grep "^## D-0021\|^## D-021 \|^## D-15[267]").
- orchestra/contracts/MERGE_SPEC.md: M31 (grep "^| M31"), BR1-BR6, AS1-AS6, RT1-RT9, RD1-RD5, SL / CK rows as needed,
  v1.66 test map (:2934 on); the version header convention.
- orchestra/contracts/tolerances.yaml and gates.yaml: the P4 / P4a blocks (structure to copy).
- src/parcels/gpu/interfaces.py, src/parcels/kelp/interfaces.py, src/parcels/kelp/io/interfaces.py (stub style).
- bench/README.md, bench/release.py (the case 1 release rule).

**Files you may write.** orchestra/contracts/MERGE_SPEC.md (new version block v1.67+, rows marked proposed),
orchestra/contracts/tolerances.yaml (P5 block), orchestra/contracts/gates.yaml (P5 block), interfaces.py stubs needed
for Phase 5 (only new stubs / signatures, raising NotImplementedError), and your report. No tests, no implementation.

**Contract sections.** As above. **Tests that must pass.** None (contract draft); the YAML files must parse.
**Attempt budget.** One session; if it runs long, write the benchmark case 2 rows (item 0) and the G5.x rows first and
leave the rest as a numbered "not done" list.
**Dependencies.** gate-P4 (D-156).
**Out of scope.** Changing any Phase 4 number or tolerance; implementation; tests; fixtures.
**Report.** Final message: rows added (ids), OPENs with options and recommendations, files changed, not done. Hand it
back once. Saved by the conductor as orchestra/reports/P5-T1-architect.md.

**Addendum (human, 2026-12-01, D-158) — for P5-T1b if P5-T1 did not include it.** Item 0 becomes three release layouts
on the October 2013 month, each at 1M and 2M distinct starts, GPU and CPU: (a) the Peru release area (realistic);
(b) uniform over the whole wet domain in 3-D (worst case for memory access); (c) a band along the whole coast plus near
the open boundaries (boundary stress). Define for each: the sampling rule (seeded, distinct, wet cells only, depth
rule; band widths for (c)), and the release time(s). For (c) add a G4.1-style parity check: GPU vs CPU status codes and
positions per particle id over >= 10 days (gate or report: propose, with tolerances referencing P4.G4.1), reporting
the counts of particles that hit land, left through open edges, or entered partial bottom cells. Layout (a) is the
performance baseline unless you propose otherwise (OPEN).
