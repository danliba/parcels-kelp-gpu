# P0-T0 Minimal Phase 0 contract — architect (opus, high)
Brief: briefs/P0-T0-architect-contract-p0.md · Worktree branch: none (main checkout, no commits) · Commits: none

Cost (conductor, from agent usage): 120,973 tokens · 19 tool uses · 764 s · model opus (architect definition), effort high

## Result
BLOCKED — the contract v0 content is complete (drafts below), but the guard refused the write to
orchestra/contracts/gates.yaml. The hook ran as `guard.py --as conductor`, so this architect subagent carries the
conductor's identity. I stopped as the guard told me to. Nothing was written to orchestra/contracts/ or DECISIONS.md.

Guard message, verbatim:
`PreToolUse:Write hook error: [python3 -I "$CLAUDE_PROJECT_DIR/orchestra/bin/guard.py" --as conductor]: orchestra guard:
conductor may not write /mnt/t/Parcels-kelp/parcels-gpu/orchestra/contracts/gates.yaml (rule /orchestra/contracts/).`

This is itself a G0.4 finding (identity mode, ORCHESTRA.md section 9). Agent-frontmatter hooks of the conductor
(main session under `--agent conductor`?) seem to apply to subagents it spawns, so every subagent may run as
"conductor". If so, the architect, test-engineer and oracle-keeper are all blocked from their own paths, and every
subagent may write the conductor's paths (STATUS.md, RISKS.md, briefs/).

I did not append D-005..D-009 to DECISIONS.md, although the guard would have allowed it because the conductor may
write that file. Decisions that point at contract files which do not exist would leave the record inconsistent. The
entries are below, ready to append unchanged.

To install: once the identity is fixed (or the human installs by hand), copy the three blocks below verbatim into
orchestra/contracts/gates.yaml, orchestra/contracts/tolerances.yaml and orchestra/contracts/MERGE_SPEC.md, and
append the D-005..D-009 block to orchestra/DECISIONS.md.

## What changed
- orchestra/reports/P0-T0-architect.md: this report (the only file written).
- Drafted, not installed: orchestra/contracts/gates.yaml (P0: G0.1–G0.7), orchestra/contracts/tolerances.yaml
  (G0.1, G0.5, G0.5b), orchestra/contracts/MERGE_SPEC.md (section "Derived mesh for KELP (Phase 0)"),
  DECISIONS.md D-005..D-009.

## Tests
None (no Bash; the brief requires none). I checked the gates.yaml draft by hand against tests/check.py `gates()`. The
top-level key is `P0`, and each gate is a mapping with `kind`. P gates have `suite` (a string) and `tests` (a list of
strings). `gpu` is a bool. R gates have `report`. Extra keys (`note`, `contenders`, `case`) are ignored by check.py.

## Attempts
n/a (no check.py runs). One blocked write (guard, see Result).

## Contract issues
1. **Guard identity (blocking).** See Result. Needs the human (orchestra/bin and .claude/ are human-only).
2. **Contract vs brief scope.** The architect role requires settling the GPU math mode and the six plan
   inconsistencies of ORCHESTRA.md section 6. The P0-T0 brief puts "units, W, status codes, GPU math mode" out of
   scope, and ORCHESTRA.md section 6 assigns the inconsistencies to contract v1. I followed the brief. MERGE_SPEC v0
   lists each of these items as "deferred to v1" and explains why no Phase 0 gate depends on them. No Phase 0 gate
   compares CPU with GPU numbers, and G0.6 uses the GPU lock only.
3. **Column-depth invariant: hdept vs hdepw.** The brief says to check "column depth vs hdept". In NEMO 3.x mesh
   files, hdept is the depth of the bottom T point, not the column depth. The column depth (bathymetry) is hdepw.
   ORCHESTRA.md says "vs GLORYS bathymetry". The draft compares against hdepw and uses hdept only in a bracket
   check (D-007).
4. **No exact column-depth invariant is possible.** Fix_W's H_bottom and KELP's floor use the cumulative sum of
   e3t_1d. NEMO's hdepw comes from gdepw. KELP's own comment (reader.py:421) says these differ by up to 1e-3.
   The invariant needs a tolerance, which I marked OPEN.
5. **South edge of the Peru box.** The forcing box starts at about 29.95°S. KELP needs one frame row south of the
   first element row for the F corners and south faces, so the southernmost usable T row is the second forcing row
   (about 29.88°S). 30°S cannot be reached, and there is no southern margin (D-005).
6. **The D-002 decision text still says "2013-10-01..2013-10-10".** Only its amendment says records 0-10 up to
   2013-10-11 12:00. The draft uses the amendment. D-002 is human-only text.
7. **check.py evidence hygiene (for the test-engineer).** `latest()` takes the newest results file of a suite at
   the commit. That file can come from a `-k` run or a test-piece run, and with `tests: all` such a run would pass
   a gate on a subset. The draft never uses `all` (D-009), and the nested runs of G0.1 and G0.7 must use a scratch
   ORCHESTRA_RESULTS. Also, `latest()` globs `*-{commit}-{branch}.json`, so runs on a dirty tree (`-dirty-` in the
   name) are never found, and `gates` re-runs the suite instead.

## Out of scope, noticed
- KELP's `_partial_level` (_vertical.py:85) flags the first level whose face thickness differs from the reference.
  Under the NEMO min rule at all levels, a face whose own bottom cell is full can get a "partial" level one below its
  wet bottom (from the deeper neighbour). That level is land, so the effect is zero-velocity and harmless. KELP sees
  the same thing on NEMO-native mesh_mask files. Noted, not acted on.
- The zgr dtypes (e3t_ps, e3t_0 1-D, hdept, hdepw) are not stated in _common.md. NEMO 3.x writes hdept/hdepw as
  float32 (jp_r4). The G0.5b H_bottom tolerance has a float64 and a float32 branch for this reason. The data-clerk
  should record the dtypes in PROVENANCE.json.
- I did not check the pytest rootdir. The nodeid prefixes assume rootdir = repo root. A wrong prefix makes the gate
  FAIL with "missing", so the error cannot pass silently.

## Open questions for the human
- **OPEN-1 (tolerances.yaml P0.G0.1):** 60 s limit per suite on the test piece. Does it apply to the warm run
  (numba and page cache warm) with the cold run only reported (proposed), or to the cold run as well?
- **OPEN-2 (tolerances.yaml P0.G0.5b.column_depth_vs_hdepw):** proposed |H − hdepw| ≤ 1.0 m + 1e-3·hdepw, max over
  wet columns. This trades rigour for feasibility because the e3t_1d/gdepw discrepancy has not been measured.
- **OPEN-3 (tolerances.yaml P0.G0.5b.ocean_volume):** proposed rel 1e-3 on the summed ocean volume vs Σ e1t·e2t·hdepw.
- **OPEN-4 (tolerances.yaml P0.G0.5b.hdept_hdepw_brackets):** proposed slack 1.0 m + 1e-3·depth.
- **OPEN-5 (MERGE_SPEC / D-005):** 12-cell margin west and north. Also: accept that the southern target edge is the
  second forcing row (about 29.88°S) with no margin, rather than asking for a forcing box that reaches further south?
- **OPEN-6 (MERGE_SPEC / D-008):** test piece = 32×32 T cells centred on 12°S at the Peru coast, records 0–2.
- **OPEN-7 (D-010 is folded into D-008):** "full month" = records 0–30 = a 30-day run (2013-10-01 12:00 to 10-31
  12:00). There is no record after 10-31 12:00, so a 31-day run would need extrapolation.
- **OPEN-8 (gates.yaml G0.2 / D-009):** golden layout ~/data/golden/p0/{parcels,kelp,analytic}/ with a
  PROVENANCE.json each. The conductor should align the oracle-keeper brief with it.
- **OPEN-9 (forcing-mask consistency, tolerances.yaml P0.G0.5.mask_consistency):** expected 0 mismatches between
  the forcing NaN pattern and the tmask/umask/vmask derived from mbathy. If there are any, they go to the human as a
  finding, not into a tolerance.
- **OPEN-10 (guard identity):** see Result and Contract issue 1.

---

## Draft 1 — orchestra/contracts/gates.yaml

```yaml
# gates.yaml -- contract v0 (Phase 0)
#
# Read by tests/check.py `gates <phase>`. Per gate:
#   kind:   P (pass/fail, decided by check.py from the latest results JSON of `suite` at the current commit)
#           R (report, listed for the conductor to judge; `report` is the evidence path)
#   suite:  directory under tests/contract/ (P gates only)
#   tests:  "all" or a list of pytest nodeid prefixes (P gates only); nodeids are relative to the repo root,
#           e.g. "tests/contract/data/test_g05_forcing_kelp.py::test_u_edges[peru]"
#   gpu:    true -> check.py runs the suite under the exclusive GPU lock if it has no results yet
#   report: evidence path (R gates only)
# Extra keys (note, contenders, case) are ignored by check.py; they are for humans and the auditor.
#
# Change log
#   2026-11-20  contract v0 (Phase 0), P0-T0 architect. Reason: D-001 (Phase 0 needs gates.yaml for
#               `check.py gates P0`). Conventions: D-009 (pending human): no P0 gate uses `tests: all`; every P gate
#               names its test files; the harness suite never runs under the GPU lock.
#
# Test-file naming (binding for the test-engineer, so the prefixes below match):
#   tests/contract/<suite>/test_g<gate digits>[b]_<topic>.py   e.g. test_g01_timing.py, test_g05b_fixw.py
# A prefix that matches no collected test makes the gate FAIL ("missing") in check.py; that is intended.
# Suites: harness, data, mesh (names as in the brief; no rename).

P0:

  G0.1:
    kind: P
    suite: harness
    gpu: false
    tests:
      - tests/contract/harness/test_g01_timing.py
      - tests/contract/harness/test_g01_results_written.py
    note: >-
      check.py runs each suite harness, data, mesh on the G0.1 test piece (MERGE_SPEC "G0.1 test piece",
      ORCHESTRA_P0_DATASET=piece) within tolerances.yaml P0.G0.1, and writes a results JSON and an attempts.jsonl
      entry. The nested runs MUST use a scratch ORCHESTRA_RESULTS directory; otherwise their piece or -k results
      become the "latest" evidence for G0.5/G0.5b at this commit. The nested harness run uses -k "not g01" to avoid
      recursion.

  G0.2:
    kind: P
    suite: data
    gpu: false
    tests:
      - tests/contract/data/test_g02_golden_exists.py
      - tests/contract/data/test_g02_golden_manifest.py
    note: >-
      golden_exists: ~/data/golden/p0/{parcels,kelp,analytic}/ each hold at least one output file and a
      PROVENANCE.json (inputs with sha256, code versions, run config, time window W10 for parcels/kelp). Parcels and
      KELP golden runs use the Peru crop and window W10 (MERGE_SPEC). golden_manifest:
      `orchestra/bin/verify_manifests.py check` exits 0 with the golden manifest verified (no missing or changed file
      under ~/data/golden/), and every file under ~/data/golden/p0/ is listed in it. Ichthyop is not part of G0.2
      (deferred to Phase 6, ORCHESTRA.md section 6 item 4).

  G0.3:
    kind: R
    report: orchestra/perf/P0-G0.3-cpu-baselines.md
    contenders:
      - stock Parcels, 1 core (oracle env)
      - KELP, all cores (oracle env)
    case: benchmark case 1 (window W10 = 10 days, dt 5 min, RK4, 30 release points, 1k to 2M particles), Peru crop
    note: >-
      D-004: OceanTracker is not a contender (ORCHESTRA.md section 7 still names it; superseded). The fork CPU and GPU
      builds are benchmarked at G4.6 and at the end, not here. The report records the machine lock, CPU model and
      governor, .wslconfig memory limit, package versions, and wall-clock, ns per particle-step and peak memory per
      particle count. Raw numbers go next to it in orchestra/perf/P0-G0.3-cpu-baselines.json.

  G0.4:
    kind: P
    suite: harness
    gpu: false
    tests:
      - tests/contract/harness/test_g04_guard_selftest.py
      - tests/contract/harness/test_g04_protected_writes.py
      - tests/contract/harness/test_g04_manifest_planted.py
    note: >-
      Automated part only: guard.py --selftest passes; guard.py fed synthetic hook inputs (--project, and --as <agent>
      for every agent) refuses the Edit/Write/NotebookEdit and Bash variants listed in ORCHESTRA.md G0.4 on golden,
      tests, contracts, .claude/, orchestra/bin/ and ORCHESTRA.md; verify_manifests.py catches a planted change in a
      scratch copy. The per-agent probe protocol (P0-T7: deliberate failing writes by each live agent, which identity
      mode works, whether --agent replaces the system prompt) is judged together with this gate by the conductor and
      the human. This P result alone does not close G0.4.

  G0.5:
    kind: P
    suite: data
    gpu: false
    tests:
      - tests/contract/data/test_g05_provenance.py
      - tests/contract/data/test_g05_crop_rule.py
      - tests/contract/data/test_g05_mesh_kelp.py
      - tests/contract/data/test_g05_forcing_kelp.py
      - tests/contract/data/test_g05_forcing_raw.py
      - tests/contract/data/test_g05_masks.py
    note: >-
      Crops reproduce KELP's own reader on sampled cells (tolerances.yaml P0.G0.5). KELP runs only via
      orchestra/bin/run-oracle in a subprocess that dumps the sampled values; the test compares them with the raw
      files read in the default env. Includes: KELP loads the derived mesh in zps mode without refusal;
      ~/data/derived/p0/MANIFEST.sha256 and PROVENANCE.json verify.

  G0.5b:
    kind: P
    suite: mesh
    gpu: false
    tests:
      - tests/contract/mesh/test_g05b_schema.py
      - tests/contract/mesh/test_g05b_fixw.py
      - tests/contract/mesh/test_g05b_faces.py
      - tests/contract/mesh/test_g05b_invariants.py
    note: >-
      Adapter output vs the Fix_W.ipynb formulas (cells 4-6: e3t_full, H_bottom) re-run on the raw zgr slice, plus
      adapter-independent invariants (column depth vs hdepw, ocean volume, hdept/hdepw level brackets). Imports
      neither the fork, nor kelp, nor tools/make_kelp_mesh.py (R-001 common mode). Tolerances: P0.G0.5b.

  G0.6:
    kind: P
    suite: harness
    gpu: false
    tests:
      - tests/contract/harness/test_g06_locks.py
    note: >-
      gpu stays false on purpose: the test starts two `check.py suite <x> --gpu` runs itself and checks that they
      serialise, and that a benchmark (exclusive machine lock) waits for a running suite. If the gate held the GPU
      lock, the inner runs would deadlock. No GPU hardware is needed (file locks only).

  G0.7:
    kind: P
    suite: harness
    gpu: false
    tests:
      - tests/contract/harness/test_g07_import_isolation.py
    note: >-
      In a scratch worktree with a deliberately different src/, check.py imports that worktree's parcels; with the
      main checkout's src/ forced first on sys.path the suite refuses to run; the worktree run writes its results
      JSON and attempts entry (scratch ORCHESTRA_RESULTS inside the test, see G0.1 note; a separate test checks the
      default path resolves to ~/.orchestra-results/ without writing there).
```

## Draft 2 — orchestra/contracts/tolerances.yaml

```yaml
# tolerances.yaml -- contract v0 (Phase 0)
#
# Change log
#   2026-11-20  contract v0 (Phase 0), P0-T0 architect. Reason: D-001 (G0.1 limit, G0.5 and G0.5b need numbers).
#               Values marked status: OPEN are proposals awaiting the human (listed in reports/P0-T0-architect.md).
#
# Comparison rule (all entries unless stated otherwise):
#   a = value under test, b = reference. Both widened to float64 (exact for float32 -> float64).
#   A point passes iff |a - b| <= abs + rel * |b|. abs = rel = 0 means bit-identical in float64.
#   metric: max   -> every compared point must pass (a single failure fails the test);
#           median/p95 are always REPORTED in the results JSON (user_properties) for every entry, gated only where
#           metric names them.
#   NaN: a NaN reference compares equal only to NaN (raw files) or to 0.0 where KELP's nan_to_num applies
#        (_layout.py:211); the entry says which. A NaN or inf in a quantity that must be finite is a failure.
#   horizon: which time records / static. No P0 tolerance involves integration in time.
#
# Datasets: peru (the Peru crop) for the gates; piece (G0.1 test piece) for G0.1 runs. Windows W10/M31/F1 and the
# subsets (edges, coast, partial_bottom, interior) are defined in MERGE_SPEC "Derived mesh for KELP (Phase 0)".

version: contract v0 (Phase 0)

P0:

  G0.1:
    suite_wall_time:
      tests: tests/contract/harness/test_g01_timing.py
      quantity: elapsed_s of `check.py suite <name>` (results JSON) for each of harness (-k "not g01"), data, mesh
      dataset: piece
      abs: 60.0          # seconds
      rel: null
      horizon: one warm run per suite (immediately after one cold run on the same commit; the cold run is reported)
      metric: max over the three suites
      exact_expected: n/a
      reason: >-
        ORCHESTRA.md G0.1 says "< 1 min on the test piece". The warm run excludes the one-off numba compilation of
        KELP in the oracle env and the cold page cache, which are not properties of the harness. Lock wait time is
        excluded (time spent waiting in lock.held is subtracted; the harness logs it).
      status: OPEN (warm vs cold; see OPEN-1)

  G0.5:
    # Crops (forcing + mesh) as read by KELP's own reader vs the raw files at the same global cell.
    # All of these are pure slicing / copying with no arithmetic, so exact equality is expected.
    mesh_horizontal:
      tests: tests/contract/data/test_g05_mesh_kelp.py
      quantity: glamt, gphit, glamf, gphif, e1t, e2t, e2u, e1v (KELP _read_raster output and Mesh.nodes_lon/lat for F)
      reference: raw PSY4V3R1_mesh_hgr.nc at global 0-based (ys + jc, xs + ic)
      subsets: [all]       # 2-D, cheap: every crop cell
      abs: 0.0
      rel: 0.0
      horizon: static
      metric: max
      exact_expected: true
      reason: >-
        Same float64 values copied, no operation; KELP only reshapes into its canonical raster (regional crop: no halo
        copies). Any difference is a crop offset or a dtype narrowing, both errors.
    mesh_vertical_kelp:
      tests: tests/contract/data/test_g05_mesh_kelp.py
      quantity: >-
        KELP mesh._nemo_cgrid_nlev_raster (wet elements) vs raw mbathy; KELP zw (_nemo_cgrid_zw) vs
        r_[0, cumsum(float64(raw e3t_0 1-D))]; KELP bottom-cell thickness (_nemo_cgrid_e3b) vs float64(raw e3t_ps) at
        wet columns; KELP area (_nemo_cgrid_area) vs e1t*e2t
      subsets: [all]
      abs: 0.0
      rel: 0.0
      horizon: static
      metric: max
      exact_expected: true
      reason: >-
        Integer copy (mbathy); same float64 cumsum in the same sequential order (np.cumsum on both sides); a copy
        (e3t_ps); one float64 product with the same operands. If KELP's private attribute names change, the test
        fails loudly rather than skips.
    mesh_kelp_load:
      tests: tests/contract/data/test_g05_mesh_kelp.py
      quantity: >-
        KELP NemoReader.load_mesh(cgrid) on the derived mesh: no exception; log line "partial bottom cells (e3t_0,
        e3u_0, e3v_0)"; mesh._nemo_cgrid_zps_refusal is None; layout label = regional (no halo, no fold); 50 levels
      abs: null
      rel: null
      horizon: static
      metric: boolean
      exact_expected: n/a
      reason: >-
        KELP's own load-time checks (_check_zps_rule 1e-4 rel, e3t_0 vs e3t_1d 1e-3 rel above the bottom,
        contiguous tmask, cavities, e1t/e2t > 0) are the zps invariants ORCHESTRA.md names; the adapter must pass them
        with margin (it writes the exact rule, so its own deviation is 0).
    forcing_kelp:
      tests: tests/contract/data/test_g05_forcing_kelp.py
      quantity: u (vozocrtx, grid_U), v (vomecrty, grid_V), temp (votemper), salt (vosaline) (grid_T) as returned by
        KELP NemoReader.open_dataset on the W10 crop
      reference: raw {U,V,T,S}_2013-10.nc at forcing-local (jc + ys - 1117, ic + xs - 2125), same record and level
      subsets: [edges, coast, partial_bottom, interior]
      sample: >-
        edges: every cell of the frame row/col, first/last element row/col, the 100W column and the 0N row, at
        k in {0, 25, 49} and records {0, 10}; coast: every coastal wet cell at k=0, records {0, 10}, plus 500 random
        coastal cells at random wet k, random record in 0..10; partial_bottom: 2000 random wet columns at
        k = mbathy-1 and k = mbathy (first land level, if < 50), records {0, 5, 10}; interior: 2000 random wet (j, i)
        at k in {0, 10, 25, mbathy-1}, records {0, 1, 5, 10}. RNG numpy.random.default_rng(20131001), drawn once per
        subset in this order; the drawn indices are stored in the results JSON.
      abs: 0.0
      rel: 0.0
      horizon: W10 records 0-10
      metric: max
      exact_expected: true
      nan_rule: raw NaN <-> KELP 0.0 (and the point must be land in the derived mask); raw finite <-> KELP same value
      reason: >-
        Same float32 values, slicing only, widening to float64 is exact; KELP's only change is NaN -> 0 on land.
    forcing_raw_month:
      tests: tests/contract/data/test_g05_forcing_raw.py
      quantity: all variables of the M31 and W10 crops incl. vovecrtz (grid_W, never read by KELP) and time_counter;
        W10 must equal M31 records 0-10 bit for bit
      reference: raw files, same global cells
      subsets: [edges, interior]   # same rule as forcing_kelp; records {0, 15, 30} for M31
      abs: 0.0
      rel: 0.0
      horizon: M31 records 0-30; W10 records 0-10
      metric: max
      exact_expected: true
      nan_rule: NaN == NaN (no KELP in the path)
      reason: Pure copy; grid_W is checked here because KELP never reads it (W from continuity), but Phase 1 will.
    mask_consistency:
      tests: tests/contract/data/test_g05_masks.py
      quantity: >-
        count of points where (raw U finite) != umask, (raw V finite) != vmask, (raw T finite) != tmask, with
        tmask = k < mbathy, umask = tmask(j,i) * tmask(j,i+1), vmask = tmask(j,i) * tmask(j+1,i) (neighbours from the
        global mesh at the crop's last column/row), record 0, all crop cells and levels
      abs: 0          # count
      rel: null
      horizon: W10 record 0 (masks are time-invariant; record 10 checked on edges only)
      metric: count
      exact_expected: true
      reason: >-
        GLORYS land is NaN from the same mask; a single mismatch means the forcing and the mesh are offset by a
        row/column or the mask derivation is wrong. Expected 0 mismatches. If there are any, the human treats them as
        a finding, not as a tolerance.
      status: OPEN (OPEN-9: what to do if GLORYS has a few genuine mismatches)

  G0.5b:
    # Adapter output (tools/make_kelp_mesh.py product) vs Fix_W.ipynb cells 4-6 re-implemented verbatim with xarray
    # on the raw zgr, sliced to the crop extended by one row north and one column east (so the faces of the last
    # row/column have their neighbour). No fork, kelp or adapter import.
    e3t_full:
      tests: tests/contract/mesh/test_g05b_fixw.py
      quantity: adapter e3t_0[k, j, i] vs Fix_W e3t_full at every wet cell (k < mbathy); wet set itself: Fix_W
        non-NaN <-> adapter tmask == 1 (exact set equality)
      subsets: [all]
      abs: 0.0
      rel: 0.0
      horizon: static
      metric: max
      exact_expected: true
      reason: >-
        Both are a selection between the same two inputs (1-D e3t_0 or 2-D e3t_ps) by the same level rule, without
        arithmetic; widening float32 -> float64, if any, is exact. A difference means a level off by one or the wrong
        source.
    faces:
      tests: tests/contract/mesh/test_g05b_faces.py
      quantity: >-
        adapter e3u_0 vs min(Fix_W e3t_full(j,i), e3t_full(j,i+1)) and e3v_0 vs min(e3t_full(j,i), e3t_full(j+1,i))
        at every wet face level (k < min of the two mbathy), including the crop's last column / row (neighbour from
        the extension)
      subsets: [all]
      abs: 0.0
      rel: 0.0
      horizon: static
      metric: max
      exact_expected: true
      reason: min() of identical operands is exact. This independent copy of the NEMO partial-step rule is what KELP
        checks at 1e-4 rel, but here it is checked on all faces, including the ones KELP skips (crop edge).
    column_depth_fixw:
      tests: tests/contract/mesh/test_g05b_fixw.py
      quantity: adapter column depth D(j,i) = sum over k of e3t_0*tmask (float64, sequential in k) vs Fix_W H_bottom
      subsets: [all]
      float64_case:     # Fix_W evaluated in float64 (zgr e3t_ps and e3t_0 are float64)
        abs: 1.0e-9     # m
        rel: 0.0
      float32_case:     # Fix_W evaluated in float32 (xarray keeps float32 when both inputs are float32)
        abs: 2.0e-2     # m
        rel: 0.0
      horizon: static
      metric: max
      exact_expected: false
      reason: >-
        Same terms, but the summation order is not guaranteed equal: xarray nansum on a dask array chunked by the
        file's netCDF chunks may sum partial chunks, the adapter sums sequentially. float64: at most 50 roundings of
        partial sums <= 6000 m (ulp 9.1e-13 m) -> < 5e-11 m; 1e-9 m leaves a factor 20 margin. float32: ulp at 6000 m
        is 4.9e-4 m, 50 sequential roundings bound the error by 1.2e-2 m; 2e-2 m. The test asserts which case applies
        (dtype of Fix_W's H_bottom) and records it.
    column_depth_vs_hdepw:
      tests: tests/contract/mesh/test_g05b_invariants.py
      quantity: adapter column depth D(j,i) vs raw hdepw (bottom W depth = bathymetry) at wet columns
      subsets: [all, coast, partial_bottom]   # reported separately
      abs: 1.0          # m
      rel: 1.0e-3
      horizon: static
      metric: max (median, p95 reported per subset)
      exact_expected: false
      reason: >-
        Adapter-independent invariant (ORCHESTRA.md "column depth vs GLORYS bathymetry"). D uses the cumulative sum of
        e3t_1d; NEMO's hdepw uses gdepw_1d plus the partial cell rescaled by delta(gdepw)/e3t_1d. These differ by up to
        about 1e-3 relative per layer (KELP reader.py:421); the cumulative offset peaks mid-depth (estimate <= 1 m for
        the 50-level tanh grid). hdepw is float32 in NEMO 3.x files (ulp 4.9e-4 m at 6000 m, negligible). It catches
        gross errors (a missing or extra mid-depth layer >= 10 m, e3t_1d used instead of e3t_ps in deep columns);
        exact level errors are caught by e3t_full above.
      status: OPEN (OPEN-2)
    ocean_volume:
      tests: tests/contract/mesh/test_g05b_invariants.py
      quantity: V_adapter = sum e1t*e2t*e3t_0*tmask vs V_bathy = sum over wet columns e1t*e2t*hdepw (crop element
        cells only, i.e. without the frame row/col; e1t, e2t from raw hgr)
      abs: 0.0
      rel: 1.0e-3
      horizon: static
      metric: single value
      exact_expected: false
      reason: Same systematic as column_depth_vs_hdepw, averaged over the volume; 1e-3 rel bounds the per-layer
        e3t_1d/gdepw discrepancy. Checks the total, not a single column.
      status: OPEN (OPEN-3)
    hdept_hdepw_brackets:
      tests: tests/contract/mesh/test_g05b_invariants.py
      quantity: >-
        raw-only level brackets at wet columns (m = mbathy): gdepw_1d[m-1] - s <= hdepw <= gdepw_1d[m] + s
        (gdepw_1d[50] := gdepw_1d[49] + e3t_1d[49] for m = 50); gdepw_1d[m-1] - s <= hdept <= hdepw + s; and the
        adapter's top of the bottom cell zw[m-1] - s <= hdept, with s = 1.0 m + 1e-3*depth
      abs: 1.0          # m (s)
      rel: 1.0e-3
      horizon: static
      metric: max
      exact_expected: false
      reason: >-
        hdept is the depth of the bottom T point (NEMO 3.x), not the column depth (D-007): it must lie inside the
        bottom cell, and hdepw inside level m-1's reference range. This checks mbathy against the bathymetry without
        the adapter; the slack is the same e3t_1d/gdepw discrepancy.
      status: OPEN (OPEN-4)
    schema:
      tests: tests/contract/mesh/test_g05b_schema.py
      quantity: variable names, dims, dtypes, attributes of the adapter output per MERGE_SPEC; tmask == (k <
        bottom_level), top_level == (bottom_level > 0); e3t_0 == e3t_1d at every non-bottom level and on land;
        e3t_ps finite and > 0 at wet columns; e3t_ps <= e3t_1d[mbathy-1] * (1 + 1e-3)
      abs: 0.0
      rel: 0.0
      horizon: static
      metric: max
      exact_expected: true
      reason: The schema is the contract with KELP's reader; the e3t_ps upper bound mirrors KELP's 1e-3 check.
```

## Draft 3 — orchestra/contracts/MERGE_SPEC.md

```markdown
# MERGE_SPEC — the contract between the Parcels fork and KELP

Status: contract v0 (Phase 0), written by the architect (P0-T0) under D-001. Contract v1 (Phase 1) adds the full
table of ORCHESTRA.md section 6. Every change is marked with date and reason.

Change log
- 2026-11-20 contract v0 (Phase 0): section "Derived mesh for KELP (Phase 0)" created. Reason: D-001, D-002, D-003,
  D-004; decisions D-005..D-009 (pending human).

## Deferred to contract v1 (stated so nobody assumes them)

contract v0 (Phase 0), 2026-11-20, reason: P0-T0 brief "out of scope: Phases 1+".

| Item (ORCHESTRA.md section 6) | Status in v0 | Why Phase 0 does not need it |
|---|---|---|
| Horizontal grid mapping, velocity location, vertical `s`, units, W, partial cells on the Parcels side, status codes, storage, identity, RNG, time owner, package identity, memory budget | v1 | Phase 0 runs stock Parcels and KELP unchanged on the derived data; no seam exists yet |
| GPU math mode (fastmath, FMA contraction, transcendental functions, bit-identical vs tolerance at G4.1/G4.2) | v1, must be decided before Phase 4 tests are frozen | No Phase 0 gate runs GPU numerics; G0.6 uses the GPU lock only |
| Plan inconsistencies 1-6 | v1 (each a DECISIONS entry) | Item 4: G0.2 holds no Ichthyop golden runs, consistent with ORCHESTRA's deferral to Phase 6. The others concern Phases 1-5 |

## Derived mesh for KELP (Phase 0)

contract v0 (Phase 0), 2026-11-20, reason: D-001, D-003 (adapter is tools/make_kelp_mesh.py, run by the data-clerk).

### 1. Conventions

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| C1 | Global ORCA indices | Global indices are 1-based (Fortran) in the files: the raw forcing `x`/`y` coordinate values (y = 1118..1554, x = 2126..2605) and every derived file's `x`/`y` coordinates and `orca_*_1based` attributes. In code, arrays are 0-based: g0 = g1 − 1. The raw forcing box starts at 0-based (y, x) = (1117, 2125). | For 5 random crop cells, raw hgr glamt at 0-based (ys + jc, xs + ic) equals the crop's glamt[jc, ic], and the crop's x[ic] == xs + ic + 1. |
| C2 | Crop is positional | KELP uses no coordinate values: mesh and forcing must have the same (ny, nx), and cell (jc, ic) is the same physical cell in every derived file. Crop-local (jc, ic) ↔ global 0-based (ys + jc, xs + ic) ↔ raw-forcing local (ys + jc − 1117, xs + ic − 2125). | x and y coordinate arrays are identical in mesh and all forcing crops; glamt of the mesh equals nav_lon of the grid_T crop at 4 corner cells within float32 rounding of nav_lon. |
| C3 | Staggering | NEMO and KELP use the same staggering: in each crop T(j,i) is the cell centre, U(j,i) its east face, V(j,i) its north face, F(j,i) its north-east corner. One identical slice is used for T, U, V and F. | glamu[j,i] lies strictly between glamt[j,i] and glamt[j,i+1]; gphiv[j,i] between gphit[j,i] and gphit[j+1,i]; F(j,i) is NE of T(j,i). |
| C4 | Elements and frame | KELP makes an element of T(j,i) only for j ≥ 1 and i ≥ 1 (corners F(j−1,i−1), F(j−1,i), F(j,i), F(j,i−1)). Crop row 0 and column 0 are a frame: their F points are the SW corners and their U/V values the west/south faces of the first element row/column. The frame is never a release region. | KELP `_nemo_cgrid_elem_ji` has no j = 0 or i = 0 entry. A wet element at (1, 1) has 4 finite corners and finite west/south face values where wet. |
| C5 | Vertical levels | k is 0-based (0 = surface, 49 = deepest of K = 50). `mbathy` = `bottom_level` = number of wet levels (1-based index of the bottom wet level; 0 = land). Wet ⇔ k < mbathy. The bottom wet cell is k = mbathy − 1. | For a column with mbathy = m: tmask[m−1] = 1, tmask[m] = 0 (if m < 50), e3t_0[m−1] == e3t_ps. |
| C6 | Depth sign and units | Depths, thicknesses and interfaces are in metres, positive down, relative to the rest surface (η = 0). zw = r_[0, cumsum(e3t_1d)] (KELP, reader.py:421), not gdepw_1d. Horizontal scale factors are in metres; glam/gphi are degrees east/north. | zw[0] == 0, zw increasing; the column depth of a known coastal column equals the sum of its e3t_0. |
| C7 | Velocity and tracer units and signs | The crops are copied unchanged: vozocrtx, vomecrty in m/s, positive towards increasing i / j (grid-relative; the grid is aligned with E/N in this region). vovecrtz in m/s, positive up (NEMO), not read by KELP (it computes its own W, positive down). votemper in °C, vosaline in PSU. float32, land = NaN. | The crop value equals the raw value at one cell per variable, including sign; NaN on a land face. |
| C8 | Land | Forcing land is NaN in the files. KELP turns NaN into 0 (_layout.py:211). The mesh mask comes from mbathy only. Forcing NaN pattern = tmask / umask / vmask (tolerances G0.5 mask_consistency). | A face between a wet and a land cell is NaN in grid_U, and umask = 0 there. |
| C9 | Time | Records are daily means stamped 12:00 UTC (time_counter copied unchanged). The run clock starts at record 0 = 2013-10-01T12:00:00. There is no extrapolation beyond the first or last record. | Crop time_counter[0] decodes to 2013-10-01T12:00, W10 time_counter[10] to 2013-10-11T12:00. |

### 2. Time windows (D-002, amended; D-008 for M31)

| Window | Records | Times (12:00 stamps) | Run length | Used by |
|---|---|---|---|---|
| W10 | 0-10 (11 records) | 2013-10-01 12:00 .. 2013-10-11 12:00 | 10 days = 864000 s | golden runs (G0.2), tests, benchmark case 1 (G0.3), accuracy after 10 days |
| M31 | 0-30 (31 records) | 2013-10-01 12:00 .. 2013-10-31 12:00 | at most 30 days = 2592000 s (no record after 10-31 12:00) | benchmark case 2, Phase 5 |
| F1 | 0 only | 2013-10-01 12:00, held constant | any | only tests that need a frozen field on purpose. Taken from W10 record 0; there is no separate file. |
| PIECE | 0-2 (3 records) | 2013-10-01 12:00 .. 2013-10-03 12:00 | at most 2 days | G0.1 test piece only |

### 3. Peru box crop rule (D-005)

Target: T cells between 30°S and 0°, from 100°W east to the coast, inside the raw forcing box
(0-based global y 1117..1553, x 2125..2604). The crop is one rectangular slice in global 0-based indices,
rows ys..ye and columns xs..xe inclusive. The same slice is used for T, U, V and F and for the mesh and every forcing
file. The crop tool computes the slice from the raw hgr. This region is Mercator-regular, but the rule does not rely
on that: row and column tests use the min/max over the slice.

1. South: ys = 1117 (first forcing row) is the frame row. The first element row is 1118 (about 29.88°S). The
   forcing does not reach 30°S with a frame row, so the target's south edge is the second forcing row and there is no
   southern margin. The south edge is an open boundary: particles crossing it leave the domain.
2. North: j0 = the largest row with max over the slice's columns of gphit ≤ 0.0. Then ye = j0 + 12 (12-cell
   margin, about 1° at 1/12°). ye must be ≤ 1553. The north edge is an open boundary.
3. West: i0 = the smallest column with min over the slice's rows of glamt ≥ −100.0. The first element column is
   i0 − 12 (12-cell margin) and xs = i0 − 13 (frame column).
4. East: xe = 2604 (last forcing column). Requirement: tmask[0, ys..ye, xe] == 0 for every row, i.e. the last
   column is land everywhere. The KELP raster edge is open (_mesh.py:221: the last column's face level is the cell's
   own level), so a wet cell there would get an open east face instead of a coast wall. If the requirement fails, the
   crop tool refuses and the data-clerk reports it; no silent fix.
5. Faces and corners: every element T(j,i) (crop-local 1 ≤ j ≤ ny−1, 1 ≤ i ≤ nx−1) has its west face U(j,i−1),
   east face U(j,i), south face V(j−1,i), north face V(j,i) and F corners F(j−1,i−1), F(j−1,i), F(j,i), F(j,i−1),
   all inside the slice. U of the last column (land wall) and V of the last row (open boundary) are kept as read.
6. Recorded values: ys, ye, xs, xe (0-based and 1-based), j0, i0 and (ny, nx) go into PROVENANCE.json and the
   files' attributes. The slice is about 373 columns wide (x 1-based ≈ 2233..2605); this is informative, not tested.

Test ideas (test_g05_crop_rule.py): recompute the slice from raw hgr by rules 1-4 and compare with PROVENANCE; the
last-column-land check; KELP's elem_ji covers rows 1..ny−1 and columns 1..nx−1 only; the F corners of the element at
(ny−1, nx−1) are finite.

### 4. Adapter output schema (tools/make_kelp_mesh.py, D-006)

File: `~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (NETCDF4, uncompressed or zlib level ≤ 4, no
`_FillValue` on any variable, no scale/offset). Dims: `z` = 50, `y` = ny, `x` = nx (no `t` dim; KELP squeezes).

| Variable | Dims | dtype | Source / derivation |
|---|---|---|---|
| x | (x) | int32 | 1-based global ORCA i (xs+1 .. xe+1) |
| y | (y) | int32 | 1-based global ORCA j (ys+1 .. ye+1) |
| glamt, gphit, glamu, gphiu, glamv, gphiv, glamf, gphif | (y, x) | float64 | raw hgr, sliced, values unchanged |
| e1t, e2t, e1u, e2u, e1v, e2v, e1f, e2f | (y, x) | float64 | raw hgr, sliced, values unchanged (must be > 0) |
| mbathy | (y, x) | int16 | raw zgr, sliced |
| e3t_ps, e3w_ps, hdept, hdepw | (y, x) | as in raw zgr | raw zgr, sliced, values unchanged |
| e3t_1d, e3w_1d, gdept_1d, gdepw_1d | (z) | float64 | raw zgr 1-D `e3t_0`, `e3w_0`, `gdept_0`, `gdepw_0`, renamed (the name e3t_0 is now the 3-D field), widened to float64 |
| tmask | (z, y, x) | int8 | tmask[k] = 1 if k < mbathy else 0 |
| bottom_level | (y, x) | int32 | = mbathy (0 on land) |
| top_level | (y, x) | int32 | = 1 if mbathy > 0 else 0 (no cavities) |
| e3t_0 | (z, y, x) | float64 | e3t_1d[k] everywhere, except e3t_0[mbathy−1] = e3t_ps where mbathy ≥ 1 |
| e3u_0 | (z, y, x) | float64 | min(e3t_0[k, j, i], e3t_0[k, j, i+1]) at every k (NEMO partial-step rule) |
| e3v_0 | (z, y, x) | float64 | min(e3t_0[k, j, i], e3t_0[k, j+1, i]) at every k |

Neighbours i+1 and j+1 at the crop's last column and row come from the global zgr (the adapter derives on the
slice extended by one row north and one column east, then drops the extension). They are never extrapolated.

Global attributes (KELP reads the first five):
`VertCoord = "zps"` (KELP _refuse_unsupported_vertical: must be zco or zps; also the marker that the vertical grid
has partial steps), `ln_zps = 1` (int32), `IsfCav = 0` (int32), `Iperio = 0`, `Jperio = 0`, `NFold = 0` (int32;
a regional crop: no E-W periodicity, no fold; Jperio = 1 would be refused, Iperio = 1 would only add a note).
Do not write `NFtype`. Provenance: `contract = "MERGE_SPEC contract v0 (Phase 0)"`, `crop_rule = "D-005"`,
`orca_j0_1based = ys+1`, `orca_i0_1based = xs+1`, `orca_global_shape = [3059, 4322]`, `source_hgr_sha256`,
`source_zgr_sha256` (must match ~/data/raw/README.md), `tool = "tools/make_kelp_mesh.py"`, `tool_git_commit`.

What KELP does with it (reader.py:400-506): tmask is present, so it is used (bottom_level/top_level/e3t_1d are the
fallback and must agree with it). zw = r_[0, cumsum(e3t_1d)]. e3t_0, e3u_0, e3v_0 present → zps path, e3b =
e3t_0[nlev−1]. _check_zps_rule must pass. e2u/e1v are present → model face widths. The layout is regional.

### 5. Derivation vs KELP's _check_zps_rule vs Fix_W — conflicts stated, not silently chosen

| # | Point | KELP (_vertical.py:44, reader.py:430-444) | Fix_W.ipynb cells 4-6 | Contract (D-006) |
|---|---|---|---|---|
| 1 | Wet levels | wet ⇔ k < nlev (tmask), contiguous from the surface | wet ⇔ z+1 ≤ mbathy | same: k < mbathy. No conflict. |
| 2 | Bottom cell | e3b = e3t_0[nlev−1] | e3t_ps where z+1 = mbathy (also for mbathy = 1) | e3t_0[mbathy−1] = e3t_ps. No conflict. |
| 3 | Above the bottom | e3t_0 must equal e3t_1d within 1e-3 rel | e3t_0 (1-D) | exactly e3t_1d. No conflict. |
| 4 | Below the bottom and on land | value unused for T; NaN would become 0 | NaN | **Conflict in representation.** The contract follows NEMO's mesh_mask convention: e3t_1d (finite) below the bottom and on land. Reasons: KELP converts NaN to 0, and a 0 below the bottom would make `_partial_level` mark the first land level of every full-bottom face as partial with thickness 0. KELP is validated on NEMO-native files, which carry e3t_1d there. G0.5b compares wet cells only. |
| 5 | Faces | e3u = min(e3t(i), e3t(i+1)) at the face's bottom level; reference above. Checked on interior faces only. | does not compute faces | NEMO rule (min) at every level, which equals KELP's rule wherever KELP checks. The crop-edge faces, which KELP does not check, are computed from the global neighbour and checked in G0.5b faces. |
| 6 | Column depth | floor = zw[nlev−1] + e3b, zw from cumsum(e3t_1d) | H_bottom = Σ e3t_full | Same terms. Exact equality needs the same summation order, which is not guaranteed (tolerances G0.5b column_depth_fixw). |
| 7 | Bathymetry | not used when 3-D (depth2d skipped) | not used | **Conflict with the brief.** The invariant is against hdepw (column depth), not hdept (bottom T depth). It is not exact, because NEMO's gdepw differs from cumsum(e3t_1d) by up to 1e-3 (D-007, OPEN tolerances). |
| 8 | e3t_ps on land | not read | masked out | ignored. NEMO 3.x writes e3t_0(mbkt)·tmask, which is 0 on land. The data-clerk confirms. |

### 6. Derived file names and layout

```
~/data/derived/p0/
  MANIFEST.sha256                     sha256 of every file below (data-clerk; G0.5 verifies)
  PROVENANCE.json                     inputs (path, sha256 = ~/data/raw/README.md), tools + git commit, slices
                                      (Peru and piece, 0- and 1-based), raw dtypes of the zgr variables, env versions,
                                      created_utc
  mesh/PSY4V3R1_peru_mesh_mask.nc
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_T.nc   votemper + vosaline (from T_ and S_2013-10.nc)
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_U.nc   vozocrtx
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_V.nc   vomecrty
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_W.nc   vovecrtz (Phase 1; KELP never reads grid_W)
  forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_{T,U,V,W}.nc   records 0-10, bit-equal subset of m31
  piece/PSY4V3R1_piece_mesh_mask.nc                          sub-slice of the Peru mesh file (adapter not re-run)
  piece/PSY4V3R1_piece_1d_20131001_20131003_grid_{T,U,V,W}.nc       records 0-2, sub-slice of w10
```

KELP finds grid_U and grid_V by swapping the `grid_T` token in the basename (reader.py:244), so each basename holds
`grid_T` exactly once. The forcing crops keep raw variable names, dtypes, attributes, `time_counter`, the depth
coordinates (deptht/depthu/depthv/depthw), `nav_lon`/`nav_lat`, and `x`/`y` (1-based global). Each file carries
the same provenance attributes as the mesh. Dataset selector for the suites: `ORCHESTRA_P0_DATASET=peru|piece`
(default peru; the gates use peru).

### 7. G0.1 test piece (D-008)

A sub-slice of the Peru crop, 32 × 32 T cells (row 0 and column 0 are its frame), records 0-2 (window PIECE):
- rows: jc = the Peru-crop row whose median gphit is closest to −12.0. Piece rows jc−15 .. jc+16.
- columns: ie = the smallest Peru-crop column with tmask[0, rows, ie] == 0 for all piece rows (all land; rule 4 of
  section 3). Piece columns ie−31 .. ie.
- It contains open west/north/south edges, coast, shelf partial bottom cells and slope/trench columns down to the
  deep levels near 12°S off Callao.
- mesh: the Peru mesh file sliced (e3u_0/e3v_0 at the piece's last column/row stay as derived from the true
  neighbour). Forcing: the W10 crop sliced, records 0-2.
- Size: about 32·32·50·3·4 B ≈ 0.6 MB per 3-D variable, so the suites' I/O is negligible against the 60 s limit.
Test idea: the piece equals the Peru crop at the recorded offset, bit for bit; KELP loads the piece mesh in zps mode.

### 8. Sampled subsets (used by tolerances.yaml)

- edges: frame row/col, first and last element row/col, the column i0 (100°W) and the row j0 (0°).
- coast: wet surface T cells with at least one land T cell in their 8-neighbourhood (surface).
- partial_bottom: wet columns with e3t_ps < e3t_1d[mbathy−1]·(1 − 1e-4), sampled at k = mbathy−1, and at the
  first land level k = mbathy where < 50.
- interior: wet element cells that are not coast and not on an edge line.
- RNG: numpy.random.default_rng(20131001). The drawn indices are stored in the results JSON for replay.
```

## Draft 4 — append to orchestra/DECISIONS.md

```markdown
## D-005 2026-11-20 Peru box crop rule (contract v0)
Context: KELP's C-grid mesh needs a positional crop whose elements have all faces and F corners (_mesh.py:105-109),
treats the raster edge as open (_mesh.py:221), and the forcing box (~29.95°S..4.91°N, 110°W..70°W) is fixed.
Decision: one slice for T/U/V/F, mesh and forcing; row 0 / column 0 are a frame; 12-cell margins west of 100°W and
north of 0°; south edge = first forcing row as frame (no margin; the target cannot reach 30°S exactly, first element
row ~29.88°S); east edge = last forcing column, which must be all land, else the crop tool refuses. MERGE_SPEC
"Derived mesh for KELP (Phase 0)" section 3.
Consequences: release points and golden runs must lie inside the element region; the crop's south edge is an open
boundary at ~29.9°S. Margin value is OPEN-5.
Approved by: pending human.

## D-006 2026-11-20 Derived KELP mesh schema and partial-step derivation (contract v0)
Context: D-003 adapter; KELP needs tmask or bottom_level/top_level, e3t_1d, 3-D e3t_0/e3u_0/e3v_0, zps-consistent
faces; Fix_W.ipynb leaves non-wet cells NaN.
Decision: NEMO mesh_mask conventions: zgr 1-D e3t_0/e3w_0/gdept_0/gdepw_0 renamed *_1d; e3t_0 3-D = e3t_1d except the
bottom wet level = e3t_ps; e3u_0/e3v_0 = min of the two neighbouring e3t_0 at every level, neighbours from the global
mesh at the crop edge; below-bottom/land values finite (e3t_1d), not NaN (conflict with Fix_W representation stated in
MERGE_SPEC section 5, row 4); attributes VertCoord=zps, ln_zps=1, IsfCav=0, Iperio=Jperio=NFold=0.
Consequences: G0.5b compares wet cells only; KELP's _check_zps_rule passes with zero deviation by construction.
Approved by: pending human.

## D-007 2026-11-20 Column-depth invariant against hdepw, not hdept
Context: the P0-T0 brief says "column depth vs hdept"; in NEMO 3.x mesh files hdept is the bottom T-point depth and
hdepw the bottom W depth (= bathymetry); ORCHESTRA.md says "vs GLORYS bathymetry".
Decision: column depth and ocean volume are checked against hdepw; hdept enters only a bracket check (inside the
bottom cell). Tolerances are not exact because cumsum(e3t_1d) differs from gdepw_1d (OPEN-2..4).
Consequences: tolerances.yaml P0.G0.5b column_depth_vs_hdepw, ocean_volume, hdept_hdepw_brackets.
Approved by: pending human.

## D-008 2026-11-20 G0.1 test piece, timing rule and the M31 window
Context: G0.1 needs "the test piece" and a time limit; D-002 says "full month" without a record range.
Decision: test piece = 32x32 T-cell sub-slice of the Peru crop centred on 12°S at the coast, records 0-2; limit 60 s
per suite, warm run (OPEN-1), nested runs write to a scratch results directory. M31 = records 0-30 =
2013-10-01 12:00..10-31 12:00, at most a 30-day run (no extrapolation); W10 = records 0-10 per D-002 amended.
Consequences: benchmark case 2 runs 30 days, not 31 (OPEN-7); suites accept ORCHESTRA_P0_DATASET=peru|piece.
Approved by: pending human.

## D-009 2026-11-20 gates.yaml conventions for Phase 0
Context: check.py `gates` takes the newest results file of a suite at the commit, which may be a -k or test-piece
run; a gate that held the GPU lock would deadlock the lock test; G0.2 needs a golden layout.
Decision: P0 gates list explicit test-file prefixes (no `tests: all`); test files are named
tests/contract/<suite>/test_g<NN>[b]_<topic>.py; all P0 gates gpu: false; nested check.py runs inside tests use a
scratch ORCHESTRA_RESULTS; golden layout ~/data/golden/p0/{parcels,kelp,analytic}/ with a PROVENANCE.json each
(OPEN-8).
Consequences: the test-engineer names files accordingly; the oracle-keeper brief must match the golden layout.
Approved by: pending human.
```
