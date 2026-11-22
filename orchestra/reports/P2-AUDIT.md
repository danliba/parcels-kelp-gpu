# P2-AUDIT — Phase 2 gate audit (P2 + P2a)

Auditor: gate-auditor, session 1 (P2-AUD1, items 1-4); session 2 (P2-AUD2, items 5-9 + verdict).
Phase head audited: main @ 536f3614. Gate evidence: P2-V results at 9ad009fe (orchestra/reports/P2-V-test-engineer.md).
Phase diff: `git diff gate-P1..HEAD`. KELP source compared: E = .pixi/envs/oracle/lib/python3.13/site-packages/kelp
(kelp-tracker 1.1.0, e72e3b76). Scratch scripts of this audit live outside the repo (session scratchpad). Every check that
imports numpy / parcels / the tests ran through the run / run-oracle wrappers; deviation: the results-JSON summariser
(stdlib json only) and the rewrites of this file ran under the system `python3 -I`. Session 2: the fixture /
provenance check, the YAML comparer and the step probe ran through orchestra/bin/run; the same deviation for its
stdlib-only scripts (results summariser, stub AST compare, MERGE_SPEC row diff, file assembly).

Status: complete. Session 1 (P2-AUD1): items 1-4; session 2 (P2-AUD2): items 5-9 and the verdict, at main 536f3614 (working tree: uncommitted STATUS.md, untracked oracle/_search_copy.tmp and this file). Session 2 ran no suite and no 10-day run (7.9 GB machine); its checks read results files, git history and fixtures, plus one small step probe through orchestra/bin/run.

## Checklist

### 1. Step numerics vs contract and KELP (v1.3, v1.12, v1.17 M1-M5, v1.24 K4/K5/K10, v1.31 TR1)

Checks and evidence:
- **Verbatim port, mechanically checked.** A scratch AST comparer (every top-level def/class of the fork module vs the
  same-named def in any KELP file; equal raw text, or equal code after docstrings/comments are stripped):
  - src/parcels/gpu/step/_search.py: all 41 functions RAW-identical to kelp/core/mesh.py (delta_lon equal modulo
    docstring, kelp/core/geometry.py). Only `Mesh` differs: a trimmed dataclass (drops name, depth, sigma,
    vertical_coord, r_earth, rotation_angles and caches; adds `_kdtree_leaf_size`, which KELP sets dynamically,
    mesh.py:251/264). The odd comment "Fallback to python loops (omitted here for brevity ...)" at _search.py:1943 is
    KELP's own text (find_containing_elements is RAW-identical), not an edit.
  - src/parcels/gpu/step/_cgrid.py: `_nemo_cgrid_e3face`, `_interp_nemo_cgrid_core`, `_loop_interp_nemo_cgrid` RAW-
    identical to kelp/numerics/nemo_cgrid.py.
  - src/parcels/gpu/step/_cpu.py is a port, not a copy (as its header says, _cpu.py:1). Line-by-line vs
    nemo_cgrid.py:401-491 (`nemo_cgrid3d_step`), integrators.py:101-106 (`_z0`), 1187-1230 (`_make_stage_vels`),
    core/io.py:53-66 (`_blend_kernel`: `beta*a + alpha*b`, beta = 1 - alpha), core/geometry.py (wrap_lon, clamp_lat):
    same stage loop, same `a`/`b` tuples (_cpu.py:87-88 = _BUTCHER["rk4"]), same `ks` expressions
    (_cpu.py:486 = nemo_cgrid.py:465-466), `d = sum(bn*k ...)` left to right from integer 0 (_cpu.py:487, K10),
    same revert/where order, same "s == s0 keeps z" rule, same w diagnostic. Deviations, each value-neutral:
    (a) the fork compacts to ALIVE slots before the step (_cpu.py:457-464) where KELP evaluates every slot with an
    alive mask; all operations are elementwise or per-particle Numba loops, so no value changes; (b)
    `_cell_thickness` drops KELP's `& (partial == "shrunk")` (_cpu.py:323 vs nemo_cgrid.py:385): KELP's default and
    the reader default are "shrunk" (_mesh.py:19, reader.py:504) and the golden config sets no other value;
    (c) `_partial_level` uses `e3 != ref` (_cpu.py:174) where KELP uses `abs(e3 - ref) > 1e-4*ref`
    (_vertical.py:85): checked on the real derived mesh (scratch run): kbu/e3u and kbv/e3v identical for all
    145,470 columns; (d) `build_step_mesh` omits KELP's canonical/fold handling, pivot test and coincident-node check
    (_mesh.py:110-180) and refuses non-regional layouts instead (_cpu.py:188-189), per OPEN-1 (a); (e) the stage
    blend `(1.0 - alpha) * a + alpha * b` (_cpu.py:366) equals KELP's `beta*a + alpha*b` bit for bit.
- **Math mode (M1-M3, K10).** `grep` over src/parcels/gpu/step, src/parcels/kelp/run, _conversion.py, _wfield.py: no
  `fastmath` argument anywhere; every decorator is `@njit(cache=True)` or `@njit(parallel=True, cache=True)`
  (_search.py:251-2029, _cgrid.py:58/67/208). `parallel=True` loops are per-element prange loops copied from KELP (no
  float reductions). M2 probe run on the CPU build (scratch, Numba `@njit` default flags, shared env): a·b + c with
  a = 1+2^-30, b = 1-2^-30, c = -1 returns 0.0 (no contraction). Environment parity of the "same libm" claim:
  default and oracle envs both numpy 2.5.4, numba 0.68.1, llvmlite 0.50.0, `USING_SVML` False, CPU AVX2 without
  AVX-512 (scratch envinfo run in both envs), so NumPy and Numba cos dispatch identically for fork and fixtures.
- **Transcendentals per call site (M4, K10).** `_z0` calls `np.cos` on the stage-latitude array (_cpu.py:310-312),
  as integrators.py:106; cos inside the Numba interpolation kernel (_cgrid.py, `cosl = np.cos(yp*DEG2RAD)`) and the
  cos/sin/arccos/arcsin of the nearest-node kernels are KELP's verbatim Numba code. The P2-B1 report's list
  (P2-B1-numerics-engineer.md "Transcendentals") matches the code and the _cpu.py docstring (_cpu.py:49-55).
- **Order (M5), outcomes (v1.12), vertical (v1.3).** Surface clamp only `max(s0 + d_s, 0)` (_cpu.py:490, V5);
  OUTSIDE/INTERPOLATION_FAILED for stage failure, OUTSIDE/OUT_OF_BOUNDS for end-point failure, position reverted
  (_cpu.py:493-511), never BEACHED/SURFACE_HIT/BOTTOM_HIT. Failure reason written unconditionally as KELP
  (`_update_failure_reason`, integrators.py:143) — P2-B1 judgment call (1), resolved by the D-064 clarification.
  Non-ALIVE slots untouched (only `idx` written back, _cpu.py:507-514). `elem` hint neither read nor written.
- **K4 find_elements.** Non-finite points -> -1 without search (_cpu.py:290-295), the D-054/D-064 clarification;
  otherwise KELP's `find_nearest_nodes` + `find_containing_elements` (verbatim).
- **TR1 separate helpers.** `find_elements` (_cpu.py:281), `_level_coord` z<->s (_cpu.py:327), `_cell_thickness`
  (_cpu.py:315) are module-level functions callable outside the step. The local coordinates (xi, eta) are computed
  only inside the verbatim KELP Numba kernel `_interp_nemo_cgrid_core` (_cgrid.py:68-), which returns velocities,
  not (xi, eta): TR1's letter ("none exists only inlined in kelp_rk4_step") holds, but a Phase 6 sampler that needs
  local coordinates must factor that code out of the kernel (see issue A1-2). KELP's own T sampler
  (`sample_field_nemo_cgrid`, nemo_cgrid.py:497) uses the containing cell's T value, which needs only the element.
- **No `import kelp`** in src/parcels (grep for `import kelp` / `from kelp`: no hit). **BSD-3 notices** with KELP
  commit e72e3b76 in _cpu.py:1-30, _search.py:1-29, _cgrid.py:1-30 and _run.py:1-30 (bracket/payload/blend).

Item 1 result: the step is KELP's code (search and interpolation verbatim, driver a faithful port); math mode as
contracted on the CPU. Issues: A1-1 (minor), A1-2 (minor), A1-3 (note for Phase 4/5).

### 2. Run path vs contract (W8, ST1-ST8, T1-T6, K1-K8, C1-C6, F1-F5/R6, v1.29, U1-U6, TR2-TR3, D-064)

Checks and evidence (src/parcels/kelp/run/_run.py unless named):
- **W8 / C3 defaults.** `resolve_run_config` defaults w_source CONTINUITY, w_surface FIXW per key, on_exhausted
  "stop", w_file only with FILE (:147-166); unknown key refused naming it (:135-137). Parity tests pass both keys
  explicitly (tests/contract/p2lib.py:47 `PARITY`); G2.3's script run alone uses the defaults.
- **C1 three cases, D-053 order.** `load_run_config` (:169-200): unset -> PARCELS_KELP_MESH ("" -> "set but empty")
  else ValueError naming both variables; "" -> "set but empty"; missing / unreadable (directory -> OSError) /
  invalid TOML each named; file mesh_path rules and PARCELS_KELP_MESH is not read in case (ii). K3 (1) order in
  `_resolve_setup_config` (:594-605): PARCELS_KELP_CONFIG present -> file; else (a) fieldset source accepted iff both
  `encoding["source"]` non-empty and equal, `convert_mesh` raises nothing (any Exception caught, :585-588) and
  glamf/gphif bit-equal (`_bits_equal` on int64 views, :535-538); else (b)/(c) with the (a) reason appended to the
  error and logged as the extra INFO line (C6). C6 line format matches v1.25 C6 exactly (:680-681).
- **K3 (2)-(8).** Bitwise node check with "mesh_path does not match the fieldset" naming the source (:623-625); U/V
  dims check (:626-629); d, H from Phase 1 (:632); file_times from the fieldset time axis relative to
  `time_interval.left`, strictly increasing (:635-640); dt a non-zero whole number, time_dir = sign(dt), abs(dt) to
  the step (:646-650, :774-775); stop-mode window and whole-step checks before any step, on every execute call
  (execute_kelp :799-809); release times on step boundaries (:673, `_release_steps` :275-285); SoA from the K8 float64
  copies (`pset._pos64`, particleset.py:143-149), ids = Parcels particle_id (:664-666).
- **K5 loop.** activation -> bracket -> payload -> records cached by index (at most the bracket's two, others evicted,
  :755-757) -> blend `beta*x; r += alpha*y` with the 1e-12 snaps (:720-735; same two multiplications and one addition
  as KELP `_blend_kernel`, core/io.py:63-65) -> `kelp_rk4_step` -> `derive_parcels_state` on PENDING|ACTIVE only
  (:778-779) -> visible x, y, z cast by assignment, state (:826-828) -> user kernels on ACTIVE slots only
  (`vis`, :821, D-064 5) -> U5 t/dt bit check (:838-842) -> U2 bitwise-changed writes widened (:846-850) -> U3
  one float64 addition of dx/dy/dz, then zeroed (:851-857) -> U6 Delete -> RETIRED + `remove_indices` (:860-868)
  -> (8) 51/60 reset to Success (:864) -> (9) t += dt on ACTIVE & Success (:880-883).
- **D-064 RETIRED hold.** RETIRED & ALIVE slots are set to NOT_RELEASED for the call and restored in `finally`
  (:770-777); `derive_parcels_state` excludes RETIRED (:778); no column of such a slot is written. Meets K5 (3) as
  clarified ("implementation-defined, provided no value differs").
- **K1/K2 (scratch probe, main):** `parcels.kernels.AdvectionRK4_3D_KELP is parcels.kelp.run.interfaces...` True,
  a FunctionType; direct call raises RuntimeError naming execute; [KELP], [KELP, user] -> KELP path; [user] -> stock;
  [user, KELP], [KELP, KELP], [KELP, AdvectionRK4_3D], [KELP, user, DiffusionUniformKh] -> ValueError naming the
  kernels (kernel.py:42-75).
- **R6 read_tsw (:428-468).** Masking/scaling off, L5 dtype and scale/offset refusal before values are read, the
  variable's _FillValue, wet-point refusal naming variable, record, (k, j, i); returns float32 as stored, W positive
  up. Scratch run on main: all 11 real W10 records of votemper and vovecrtz accepted. See A2-2, A3-1.
- **TR2.** No `astuple`, `fields()`, column stacking or fixed-count copy loop in _run.py or _cpu.py (grep); the SoA
  is built and accessed by name (:224-240). **TR3:** the record cache is a dict keyed by record index (:710-717)
  holding the RecordVelocity itself (see A2-3).
- **Stock path.** kernel.py: one `_is_kelp_path` call in `Kernel.__init__` (False, no side effect, for any list
  without the KELP kernel) and one early branch in `execute`; the stock loop is textually unchanged (diff
  gate-P1..HEAD). particleset.py: every ParticleSet now keeps float64 copies of x, y, z (`_pos64`), concatenated in
  `add` and `np.delete`d in `remove_indices` (also on the stock path; memory 24 B/particle and one extra O(n)
  delete per removal, no value change). kernels/__init__.py adds one import and one `__all__` entry. This audit
  re-ran tests/test_kernel.py, test_particleset.py, test_particleset_execute.py, test_advection.py,
  test_particlefile.py, test_diffusion.py on main 536f3614: 256 passed (196 s).

Item 2 result: the run path implements the contract rows as written, including the D-053 mesh-source order and the
D-064 clarifications; the stock path is unchanged in values. Issues: A2-1 (minor), A2-2 (minor), A2-3 (minor),
A2-4 (minor), A2-5 (note).

### 3. P2a: _conversion.py packed refusal (L5), read_tsw (L3/L5, R6); _wfield.py W9 refusal (OPEN-21 (a))

- **L5 in _conversion.py** (diff gate-P1..HEAD): `_refuse_nonfloat` (float32/float64 only) and `_refuse_packed_meta`
  (scale_factor != 1 or add_offset != 0, identity accepted) (_conversion.py:227-240). Applied: `decode_land` (a) on
  its values for every kind (:247); `face_velocities` (a)+(b) on vozocrtx / vomecrty of both files before any value
  is read (`_check_file_var`, :290-293, :306-307); `face_velocities_from_sgrid` (a)+(b) on U and V with attrs and
  `.encoding` merged, plus the encoding's stored dtype (:316-322). `read_tsw` (a)+(b) on the netCDF variable before
  reading (_run.py:444-452). Every message contains "packed". Matches L5's per-function list.
- **L3 / R6 read_tsw:** see item 2. The derived-wet test `k < nlev` is applied at every (j, i) for T, S and W
  (_run.py:462), where L3 / R6 restrict the T/S refusal to element cells (1 <= j, 1 <= i): stricter than the
  contract at row 0 / column 0. On the Peru mesh row 0 and column 0 hold no wet cell (scratch run: 0 and 0), so no
  gate or real run is affected (A2-2). inf / |value| > 1e30 raise from `decode_land` without variable, record and
  (k, j, i) (_conversion.py:250-251), which L3 asks for (A3-1).
- **W9 in _wfield.py:** `_need_f64` / `_need_int` before any arithmetic in `w_from_continuity` (flux_u, flux_v,
  area; nlev), `column_depth` (zw, e3b; nlev), `surface_fix` (w, d, H; nlev), `w_at_seam` (d, H; nlev; w_cont for
  CONTINUITY) (_wfield.py:58-71, 208-209, 230-231, 259-260, 419-420, 430). `interface_depth` has no own check but
  calls `column_depth(zw, nlev, e3b)` first (_wfield.py:243-244), so zw, e3b, nlev are refused before its arithmetic.
  Messages name the argument and contain "float64" (the nlev message too). `w_file_up` accepts float32 or float64 and
  is widened once (`astype(np.float64)` before the sign flip; the float32 and float64 paths give the same bits
  because the widening is exact). fixw_* functions untouched (W9 excludes them). Matches OPEN-21 (a).

Item 3 result: P2a code matches L5, R6 and W9. Issues: A2-2 (minor, shared with item 2), A3-1 (minor).

### 4. Tests can fail and exercise their claims

Stub-failure records (results files under ~/.orchestra-results/, read with a scratch summariser):
- Freeze record P2-T3b, stubs at 014b62d046 (+ the freeze work, dirty): kelpstep
  20261122T122603264951Z-014b62d046-dirty-main.json 10 passed / 129 failed / 0 skipped; conversion
  20261122T122615642152Z-...json 93 / 68 / 0; wfield 20261122T122649569449Z-...json 45 / 39 / 0. Earlier P2-T3
  record (056d009b31): kelpstep 10 / 126, conversion 93 / 68, wfield 45 / 39. No test was skipped in any record.
- The tests that PASSED on the stubs, by id: kelpstep 7 x test_g21_golden_content (fixture facts, no fork code) and 3
  text tests of test_g23_user_script (stock sha256, one-token diff, the differ's self-test); conversion 6 x
  test_g11a_north_edge_v_only and wfield 16 x test_g14a_seam_fixw (P2a properties the Phase 1 code already met); the
  rest are the P1 tests (87 conversion, 29 wfield). This matches the P2-T3 / P2-T3b reports.
- **Can each of them fail now? Yes, all 32, shown by scratch mutation runs outside the repo on main 536f3614:**
  - kelpstep 10 (driver monkeypatches the modules' path constants to mutated scratch copies; repo and ~/data
    untouched; all 10 pass unmutated first): config dt 600 -> config test fails; KELP commit in PROVENANCE changed
    -> provenance test fails; release_lon[0] +1 ulp -> release test fails; NaN at an ALIVE lon -> nan test fails;
    time[5] +1 s -> layout test fails; one p0/kelp digest flipped in a manifest copy -> manifest test fails; one id
    relabelled in release_set.csv -> membership test fails; one byte appended to the stock script -> sha test fails;
    a second token changed in the fork copy -> one-token test fails; a broken `token_diff` -> the self-test fails.
  - P2a 22 (scratch pytest plugin, code mutants via the interface modules): W1 FIXW ignored -> 8 fail (equals[*FIXW]
    4, differs 4); W2 RESIDUAL zeroes w[0] (= P2-T3b mutant 3) -> 4 fail (equals[*RESIDUAL]); W3 w_at_seam writes
    into its inputs -> 4 fail (inputs_are_not_modified, all 4); N1 last column wet -> 6 fail (incl.
    test_last_column_has_no_wet_face; a first variant copying column nx-2 was an equivalent mutant, the column is dry
    too); N2 north-edge NaN not zeroed -> 1 fail; N3 sgrid path off by 1 ulp -> 1 fail (two_functions_agree); N4 NaN
    accepted at every face -> 3 fail (the three refusal classes). Every one of the 16 + 6 ids failed under at least
    one mutant. Consistent with the P2-T3 mutants (U last row, V first row, U first column, two FIXW mutants) and
    P2-T3b mutant 3 (4 fail / 12 pass, as reported).
- **Against tolerances.yaml P2 / P2a:** per_step records `n_bit_identical` per state and subset and gates max h, v
  <= 1e-6 m with codes exact and a finite-positions assert (test_g21_per_step.py:38-65; P2-V: 10000/10000 each);
  trajectory gates median/p95/max at t = 86400 and 864000 s only, reports all 60 times, codes at all 60 times for all
  three sets (test_g21_trajectory.py:26-28, 94-137); G2.2 asserts every row S1-S10 and >= 1 S3 (test_g22_status.py:
  76-90) and compares codes, the v1.12 state and positions at every step of every case; G2.3 user_script_diff is
  the token comparison with the recorded stock sha256 and user_script_runs runs the copy with both variables
  removed from the subprocess environment (test_g23_user_script.py:89-103). Thresholds are hard-coded in the tests
  (p2lib.py:42 ABS_STEP 1e-6; test_g21_trajectory.py:26 THRESHOLDS) and equal tolerances.yaml:758, 801-802. The only
  float tolerance not in tolerances.yaml is `np.allclose(..., atol=1e-3)` on the edge_bottom release depths
  (test_g21_golden_content.py:164), a fixture-membership check, not a gated quantity.
- **Test fixes during BUILD (D-062, D-063), diff 1c2137e4..HEAD -- tests/:** D-062 (test_g21_step_mesh.py:61-68)
  builds the non-regional layout bypassing `__post_init__` and now asserts ValueError for TWO layouts (periodic,
  fold) instead of one: stricter, not relaxed. D-063 (test_g22_derivation.py:155, :158) only guards `ast.walk(None)`;
  same findings; (test_g22_status.py:225) drops a double json decode. No assertion was relaxed. No other test edit
  since the freeze (the 9ad009fe re-freeze changed stub docstrings, not tests/contract).
- **Would a plausible wrong implementation pass?** Mostly no: per_step is bitwise-strong over 110,000 particle-steps
  and the 10-day trajectory is bit-identical (scratch run: 10000/10000 lon, lat, z bit-identical with the golden at
  day 10). Weak spots found: A4-1, A4-2, A4-3 below.

Item 4 result: every test failed on the stubs or was shown failable by a mutant; the gate entries are exercised as
tolerances.yaml says; no test fix relaxed an assertion. Issues: A4-1 (minor), A4-2 (minor), A4-3 (minor).

### 5. Manifests and edit history

Checks and evidence (session 2, P2-AUD2, main 536f3614 with the uncommitted orchestra/STATUS.md):
- `python3 -I orchestra/bin/verify_manifests.py check` -> "manifests OK", exit 0 (tests 63 entries incl.
  orchestra/contracts/**, tests/golden 66 entries incl. the 16 p2 files, INFRA 19). STATUS.md, oracle/_search_copy.tmp
  and this file are outside every scope.
- **Commits touching orchestra/contracts/ or a manifest since gate-P1 (tag object d1dfdf4c on commit af559d92), `git log gate-P1..HEAD`:** five.
  df1c2562 (INFRA: guard.py catches `sed --in-place`, +1 self-test case) — committed by the human
  (STATUS.md:230; D-048 (6) "the human handles the guard review"). 1c2137e4 (contract v1.31 + first p2 test freeze +
  p2 golden manifest) — the whole Phase 2 contract work of P2-T1a..P2-T1e lands in this one commit, with D-050..D-061
  already recorded. 3c5ce019 (re-freeze: test_g21_step_mesh.py only, D-062). d409b283 (re-freeze:
  test_g22_derivation.py, test_g22_status.py only, D-063). 9ad009fe (re-freeze: MERGE_SPEC.md only, D-064; stub
  docstrings in src/). Per commit the changed manifest lines name exactly these files (scratch diff of the manifest
  lines); no golden file changed after 1c2137e4.
- **Numbers, tolerances, gates (scratch YAML comparer, gate-P1 vs HEAD, notes / reasons stripped):** tolerances P0, P4,
  P4b identical in full; P1 differs only in G1.3 report_contents `reason` (text); P2: no pre-existing leaf removed,
  the only changed pre-existing leaf is G2.2 status_mapping `quantity` (text: S5 "within one step of the surface",
  the R-007 point by rule, D-053 / D-057); all numeric differences are NEW entries (record_forcing, soa_layout,
  step_mesh, time_bracket, state_derivation, run_config_resolver, user_writes), approved with the P2 rows (D-051 /
  D-052). The P2 numbers carried from v1 (per_step abs 1e-6, trajectory thresholds, D-038) are unchanged. P2a is new
  (D-050 / D-052). gates.yaml: P0, P2b, P4b identical; P1 differs in notes only; P2 / P2a new. tolerances.yaml and
  gates.yaml at 1c2137e4 equal HEAD (so D-062..D-064 changed neither).
- **MERGE_SPEC removed text since gate-P1** (every `-` line of the diff) belongs to rows amended under a named
  decision: OPEN-3 / W7 / W8 (D-048 (2)), L3 (D-048 (5), audit I1-1 / I2-2), M3 / M5 / M6 (sentences added, D-052 /
  D-048), S5 / S8 (D-057), S9 (D-053 (3)); each amendment carries its date / task / reason mark in the row.
- **D-054 clarifications, were they pure?** D-055 (mesh setup as the p0 run; F-P from p0; the LazyLerp blend): follows
  KELP, no number. D-058 (conductor under D-056, not D-054): adds a candidate family, keeps ">= 1 S3". D-059, D-060
  (test readings), D-061 (margins in a local plane: information only, the literal values also stored; S4 twins; edge
  choice rules): no number, tolerance, gate or outcome. D-064 (9ad009fe): MERGE_SPEC text + stub docstrings; this audit
  AST-compared both stubs d409b283 vs 9ad009fe with docstrings removed: identical (no signature or binding change).
  Items (1), (3), (5), (6) describe what KELP / the existing rules already imply. Items (2) (time_dir other than +/-1
  -> ValueError) and (4) (find_elements -> -1 for non-finite points) each add a behaviour the earlier text did not
  state, written after BUILD to match the merged code; neither touches a number, gate or tested outcome, (4) follows
  the "-1 = in no element" convention and (2) KELP's documented domain, so they fit D-054's letter, but they are
  contract-follows-code edits that no test pins (A5-1). All D-054 items are still "for the human's ratification at
  the next checkpoint" (DECISIONS.md:604, 636, 644, 652, 661, 694).
- Outside the manifests: the stubs (src/**/interfaces.py: protected by the branch check and by git history) and the
  oracle p2 scripts (pinned by sha256 in PROVENANCE.json, item 7).

Item 5 result: manifests verify; every contract change and re-freeze since gate-P1 traces to D-048..D-064; no
tolerance number or gate changed outside approved decisions. Issue: A5-1 (minor).

### 6. Gate evidence

Checks and evidence (tests/check.py read in full; results JSONs read by a stdlib-only summariser; no suite re-run
by this session, because of the memory limit; dmesg and file mtimes read-only):
- **P2-V evidence at 9ad009fe (orchestra/reports/P2-V-test-engineer.md).** kelpstep
  20261122T134041899548Z-9ad009fe18-main.json: exit 0, 139/139 passed = expected_ids/kelpstep.json (139), no missing or
  extra id, dirty false, kexpr null, no PYTEST_ADDOPTS / PYTEST_PLUGINS, every data variable unset, golden manifest
  sha 6f81ad6948 (= the current tests/golden/MANIFEST.sha256), tree_fp == tree_fp_end (de4fcdf07d). conversion
  ...133547478809Z (161/161) and wfield ...133945712555Z (84/84): same properties, same fp. So the P2-V record is clean,
  unselected, complete and default-data. 536f3614 differs from 9ad009fe only in orchestra/STATUS.md, the P2-A brief
  and the P2-V report (`git diff --stat`), so it supports the gate at HEAD in substance. Two inaccuracies in the
  report: "script run 1.30 s" is the duration of test_script_output_times_ids_and_positions (the 1-day run itself is
  in the module fixture's setup, not recorded); harness ...132948051383Z-9ad009fe18 has tree_fp 8acd362a3b !=
  tree_fp_end de4fcdf07d (the P2-A brief appeared during it), so it is not usable evidence, which "dirty=false in
  every JSON" does not say (harness is in no P2 / P2a gate).
- **Gate decisions at 536f3614 (check.py needs evidence at the current commit, so P2-V's files cannot be used).**
  gates-P2a-536f36142b.json (14:10:21Z, dirty false, fp 9f819407a2): G1.1a 74 ids, G1.4a 55 ids PASS on conversion
  ...140733020305Z and wfield ...140922563220Z (both exit 0, all ids, fp start == end == 9f81). gates-P2-536f36142b.json
  (14:25:57.955Z, dirty true: the uncommitted STATUS.md; fp a0aa52b2dc): G2.1 89, G2.2 10, G2.3 40 ids PASS
  (89 + 10 + 40 = 139, the whole suite). The first P2 decision was overwritten by this file (same name per phase and
  commit), so only the conductor's account records it.
- **Reconstruction of the two `gates P2` invocations from the results files (mtimes to the millisecond).** The six
  kelpstep runs at 536f3614 form two back-to-back chains: 13:50:38Z (ends 13:56:58.9) -> 13:56:59.4Z (ends
  14:03:42.4) -> 14:03:42.7Z (exit -9, 0 tests, ends 14:07:24), and 14:14:21.8Z (ends 14:19:57.8) -> 14:19:58.1Z (ends
  14:25:57.890) -> gates-P2 written 65 ms later. This is `gates()` calling `run_suite` once per gate
  (tests/check.py:305-307): for G2.1 `latest()` found nothing usable and ran the suite; for G2.2 `latest()` rejected
  that fresh run because its tree fingerprint changed during the run (13:50Z: 8acd362a3b -> e07b69e088; 14:14Z:
  b7324bdf88 -> a0aa52b2dc; the audit file and STATUS.md were being written) and ran it again, and so on. The first
  invocation therefore gave G2.1 and G2.2 PASS and G2.3 FAIL "failing=[] missing=all 40" on the killed third run,
  exactly as the conductor reports. In the second invocation G2.1 is consistent with the 14:14Z run (fp changed
  during the run), G2.2 / G2.3 with the 14:19:58Z run (fp a0aa52b2dc at start and end); the alternative reading (a
  separate `suite` run at 14:14Z, then `gates` re-running once) cannot be excluded from the files, but then the
  14:19:58Z run would have been used for all three.
- **Killed run: safe?** A SIGKILLed pytest never reaches `pytest_sessionfinish` (orchestra/bin/pytest_results.py
  writes the JSON only there), so run_suite stores `{"exitstatus": -9, "tests": []}` plus the metadata
  (check.py:153). Result: every gate id is "missing" -> FAIL. No false PASS is possible from a killed run. A SIGINT /
  pytest.exit run writes the records collected so far; ids not reached are missing -> FAIL. But (a) `reject_reason`
  (check.py:197-223) does not look at `exitstatus` or an empty `tests`, so the killed record stays "usable evidence":
  every later `gates P2` at the same tree state reports FAIL without re-running (safe, sticky, misleading);
  (b) for gates with a `tests` list (all of P2 and P2a) `exitstatus` is never checked (check.py:324 only for
  `tests: all`), so the -9 does not even appear in the row ("failing=[]"). dmesg (read-only) shows two python OOM
  kills: anon-rss 2.40 GB (earlier) and 3.27 GB (the one matching the conductor's account; WSL's printk clock
  cannot be mapped to wall time exactly, the boot-time mapping puts it ~16 min before the killed run's end).
- **Can a gate pass on stale, partial, dirty or other-data evidence?** Stale: no (`commit`, `branch` and
  `tree_fp` / `tree_fp_end` must equal the current values, check.py:199-217). Partial: no (every expected id must be
  present and passed / xfail; collected-but-unlisted ids FAIL; no xfail marker exists in tests/contract). Other data:
  not via the variables (ORCHESTRA_DERIVED / RAW / GOLDEN / P0_DATASET must be unset, -k / -m / -x / --lf / --sw /
  --deselect / --maxfail and PYTEST_ADDOPTS / PLUGINS rejected), but the golden check is the sha256 of the MANIFEST
  file, not of the data: an edited ~/data/golden/p2 file with an unchanged manifest passes `gates P2`, because no
  kelpstep test re-hashes the p2 fixtures (test_g21_golden_content re-hashes p0/kelp only,
  test_g21_golden_content.py:123-141); only `verify_manifests.py check` catches it (OK now). Dirty: yes by design
  (evidence matched by fingerprint, with a warning), and through the gap below a gate can PASS on a run during which
  the tree changed: **the record returned by run_suite inside gates() is used without `reject_reason`**
  (check.py:305-307), although the docstring (check.py:24-29) promises that a run whose tree changed during the run is
  never evidence. In Phase 2 the changes were orchestra/ documents only (no code, test or data), so no value is in
  doubt, but the rule the gate relies on is not enforced on that path (A6-1).
- **Machine lock in shared mode (orchestra/bin/lock.py:7-9, check.py:143).** Every `suite` run takes `machine`
  shared, so any number of suites (and the gates' chained re-runs, plus agents' scratch runs, which take no lock)
  run concurrently; only perf-runner is exclusive. Memory is not budgeted: one kelpstep run peaks at about 3.3 GB on
  a 7.9 GB WSL VM (free -m), so two kelpstep runs, or kelpstep with a 10-day run, can be OOM-killed. Consequences seen:
  a false FAIL and lost time (safe); possible: timing gates (G0.1's 60 s) failing under load. No path from an OOM kill
  to a false PASS was found (test_script_exit_code_zero asserts rc == 0 of the user-script subprocess,
  test_g23_user_script.py:108-109). (A6-2.)
- Expected ids cover the gates exactly: kelpstep 139 = G2.1 89 + G2.2 10 + G2.3 40; G1.1a 74 of conversion's 161,
  G1.4a 55 of wfield's 84 (the P1 ids of those suites are not part of P2a; all of them passed at 9ad009fe and at
  536f3614 anyway).

Item 6 result: the P2-V evidence is clean and complete, and the PASS decisions at 536f3614 rest on complete,
default-data runs of the same code; the killed run cannot produce a false PASS. check.py has two evidence gaps
(fresh runs bypass the fingerprint rule; killed records are kept as evidence and their exit status is not shown)
and the shared machine lock does not protect memory. Issues: A6-1 (major), A6-2 (minor), A6-3 (minor), A6-4 (minor).

### 7. Fixture provenance and independence

Checks and evidence (scratch script run through orchestra/bin/run; files read only):
- **Built by unmodified KELP in the oracle env.** All three PROVENANCE.json files name KELP e72e3b76 (kelp-tracker 1.1.0,
  "unmodified"), the command `orchestra/bin/run-oracle python oracle/fixture_kelp_*.py`, numpy 2.5.4 / numba 0.68.1.
  The installed package matches its wheel RECORD: 59 entries, 0 missing, 0 sha256 mismatches, no kelp .py file
  outside RECORD or newer than it; direct_url.json pins github CliDyn/kelp commit e72e3b76 (requested = installed).
  (This shows the install is unmodified now; for the build time it rests on the same files having no later mtime.)
- **Scripts pinned.** Each producing script's sha256 in PROVENANCE (fixture_kelp_step.py, fixture_kelp_bracket.py,
  fixture_kelp_edge.py, p2_common.py) equals the file on disk and the blob committed in 1c2137e4; none changed since
  (git log 1c2137e4..HEAD). At build time they were untracked (`git_status_of_scripts: ??`, repo heads 9e135e4f /
  056d009b), so the PROVENANCE hash, not git, is the link; it holds.
- **Outputs and inputs.** Every fixture file's sha256 in PROVENANCE equals the disk file and the tests/golden manifest
  line (16 data files + 3 PROVENANCE.json). Every input hash (derived mesh, W10 T/U/V, p0 kelp_traj.nc,
  kelp_config.yaml, release_set.txt, p1 static.npz, derived PROVENANCE) equals the file on disk now; the derived inputs
  also equal their manifest hash (the p0/p1 golden inputs carry no manifest field in PROVENANCE; they are in the
  golden manifest, which verifies).
- **Self-checks as claimed.** kelp_step: mesh setup exact_nearest + occupancy with grid_hash_cell bit-equal to the
  p0 golden run (D-055 (1)); wet rows / elem_ji / corners equal the P1 kelp_reader static fixture; R-007 point
  x = -79.70833587646484, j* 256, glamf column constant; 2082 probes, 0 outside-ring probes with an element.
  kelp_bracket: 2168 queries, payload semantics D-053 (4) / D-059 (2) "all", real-cache spot checks pass.
  kelp_edge: H vs mesh 0.0; 121243 / 121243 T points in their own element; replica == rk4_step, batch == alone,
  S4 twins == originals, codes 52 / 61 absent, no NaN.
- **P2-T2d report (written by the conductor from artefacts) vs PROVENANCE and cases.npz.** Every number checked
  agrees: 108 cases, rows S1 3, S2 27, S3 1, S4 28, S5 15, S6 5, S7 5, S8 14, S9 8, S10 2 (PROVENANCE self_checks and
  this audit's count of `row` in cases.npz); S2 per open edge S 10 / N 6 / W 11; skipped N at 10 m (256 tested, 0
  outflow); S3 sweep 1,508,595 + 642,265 + 2,355,245 = 4,506,105 candidates ("4.5 M"), exactly one (3, 2), at W
  (127, 1), k 4, f 0.99, a 0.1, start equal to P2-T2c's bit for bit; margins 2.67e-5 m inside / -6.60e-5 m outside,
  literal -0.73 m stored; runtime 34.6 s; script sha256 cba00d7a...0c53, p2_common e1d5103b...258e; S10 sequence
  [4, 4, 4, 1]. All float arrays float64, no NaN. Only the agent's own narrative is lost; nothing in the report is
  unsupported by the artefacts. PROVENANCE `decisions` stops at D-059 although its `info.clarifications` are the
  D-061 items (recorded after the build): cosmetic.
- **Common mode (R-001, open).** Phase 2's references are all KELP: the p0 golden trajectory and the three p2
  fixtures, and the fork's search and interpolation are KELP's code verbatim (item 1). So G2.1 / G2.2 show parity,
  by design, and cannot reveal a KELP defect (search tie-break, C-grid interpolation, RK4 driver) or a defect of the
  shared mesh adapter (tools/make_kelp_mesh.py feeds KELP and, via the derived mesh, the fork's
  `convert_mesh`; R-001). Independent evidence that remains: (i) the forcing path is an independent implementation
  (Phase 1 conversion, decode_land, read_tsw, w_from_continuity), gated bitwise against the KELP reader fixture
  (G1.1, G1.4, G2.1 record_forcing), so a reader defect on either side would show; (ii) R-001's mitigations (G0.5b
  Fix_W re-implementation, volume / hdept invariants, KELP's _check_zps_rule); (iii) the P0 stock Parcels golden
  (P0-T6) and the analytic golden ~/data/golden/p0/analytic exist, but no Phase 2 test uses them (grep: no
  "analytic" in tests/contract/kelpstep or p2lib); the first independent check of the step is G3.2b in Phase 3, whose
  cases are planar and weak on partial cells (R-006). (iv) G2.3's user script and default-W run are checked for
  running, ids, times and displacement, not against an independent reference. (A7-1.)

Item 7 result: provenance holds end to end (KELP unmodified, scripts and data pinned and verified, conductor-written
P2-T2d report matches the artefacts); independence is by design limited to the forcing path. Issue: A7-1 (minor).

### 8. float64 / dtypes, error handling, real-data / long-horizon / GPU behaviour

Checks and evidence (grep of src/parcels/gpu/step/_cpu.py and src/parcels/kelp/run/_run.py; one scratch probe on main
536f3614 through orchestra/bin/run, machine idle, peak RSS 1.0 GB: Peru mesh + StepMesh + one zero-velocity record):
- **float64 on the parity path.** SoA lon / lat / z / t_release float64 (_run.py:231-234); the step refuses any
  position that is not a 1-D float64 array and any velocity that is not float64 of the raster shape, no cast
  (_cpu.py:384-410); all mesh arrays widened with `np.asarray(..., dtype=np.float64)` before use (_cpu.py:190-191,
  258-266); file_times float64 (_run.py:638); the U2 write-back widens a changed float32 visible value
  (`astype(np.float64)`, _run.py:850) and U3 adds the increment in float64 (_run.py:853). No float32 arithmetic and no
  `np.float32` in either module; the only float32 is the Parcels-visible cast by assignment (K5 (5)), as contracted.
  Integer codes int8 / int32 checked at entry. Session 1's per-step and day-10 bit-identity (10000 / 10000) is the
  end-to-end evidence that no precision leak exists on W10.
- **Refusals.** dt not a positive whole number, time_dir not +/-1, wrong dtype / shape -> ValueError before any slot is
  written (_cpu.py:384-416); setup refusals of K3 (2)-(7) before the first step (item 2); read_tsw / conversion L5 and
  W9 refusals (item 3).
- **OPEN-30 (dt_to_next < dt), probed.** `kelp_rk4_step(..., vel_next=vel, dt_to_next=600.0, dt=1200.0)` raises
  "step endpoint past next snapshot" (_cpu.py:353-354) and leaves the slot unchanged. The run path checks at setup
  that the run window is a whole number of steps and that releases lie on step boundaries, but not that dt divides
  the record spacing (or that the start lies on a step grid that hits every snapshot). So a run that passes setup
  can abort in the middle, after output has been written: e.g. daily records, dt = 6400 s, 10 days (135 whole steps)
  crosses midnight inside step 13. KELP falls back to a steady step with a warning (OPEN-30). Not reached by any gate
  (dt 1200 s divides 86400). Option (a) of OPEN-30 (refuse at setup) also removes the mid-run abort. (A8-1.)
- **OPEN-31 (non-finite starts), probed; the behaviour is not "undefined".** With one NaN / inf position among five
  ALIVE slots, `find_elements` returns [1000, -1, -1, -1, -1] (the D-064 (4) rule), but `kelp_rk4_step` raises
  `ValueError: 'x' must be finite, check for nan or inf values` from scipy's cKDTree (exact-nearest node search,
  _search.py:48, 170; `set_exact_nearest(hm, True)`, _cpu.py:250) before any slot is written. So on the CPU build a
  single user kernel that writes NaN into x / y aborts the whole run (all particles) instead of giving that particle
  S2 as v1.30 U4 expects; KELP behaves the same (verbatim search). The OPEN-31 text ("undefined cell index") should
  be corrected before the human decides; option (a) would need a finiteness mask before the KD-tree query, i.e. a
  change of the verbatim search path. (A8-2.)
- **R-009 knife-edge S3** (W edge, element (127, 1), k 4): margins +2.67e-5 m (k4 stage inside) and -6.60e-5 m (end
  outside) (kelp_edge PROVENANCE info.s3_sweep). On the CPU it is exact (G2.2 codes and positions bitwise). It is the
  only S3 case; G2.2 and G2.3 user_writes (4) both depend on it, so a GPU end point off by > ~3e-5 m flips S3 to S2 /
  ALIVE and fails G2.2-type checks on the GPU even though the GPU is within a plausible G4.1 tolerance. Phase 4
  contract step must state the code comparison on this case (R-009 mitigation) and keep D-057 (3) (synthetic S3) as
  the fallback.
- **Per-mesh cache** (_run.py:509-531): module-global, keyed by (realpath, mtime_ns, size), at most one mesh: the
  ConvertedMesh + StepMesh stay resident for the life of the process (~1 GB RSS in the probe with one record),
  alternating meshes rebuild every time; the objects are "immutable by convention", so a caller that mutates them
  changes every later ParticleSet; a file rewritten with the same size and mtime would be served stale (the K3 node
  check catches node changes only, not e3 / area). Harmless for Phase 2; for Phase 3-5 (several sets, GPU host
  memory next to device buffers, the 7.9 GB test machine) the memory needs a release path. Per-record cache holds at
  most the bracket's two records (_run.py:755-757): bounded for long horizons.
- **Performance notes (P2-B1 report :19):** build_step_mesh cold 9.1 s / warm 1.8 s, kelp_rk4_step 10k cold 5.5 s /
  warm 0.16 s (~12.5 s cold). The probe here: mesh + StepMesh 2.4 s and first step 0.1 s with a warm Numba cache. The
  step runs Python-level NumPy around Numba kernels with a fresh cKDTree nearest-node query per stage and at the end
  (5 per step): at 0.16 s per 10k, 1M particles cost ~16 s per step on this CPU. Phase 4 cannot use cKDTree on the
  device: the GPU nearest-node search is a re-implementation that must reproduce the exact-nearest result (tie-breaks
  included) to keep G4 bit-parity of the element; Phase 5 benchmarks should report cold compile separately.
- **Only on real forcing / long horizons:** the W10 gate data keep every particle ALIVE for 10 days (session 1,
  A4-1), so mass OUTSIDE, long-lived frozen slots, K5 (8) resets and deletions at scale are first exercised by a real
  coastal run (Phase 3 / Phase 5). The month-long surface-fix run (G1.4b) and profiles of W (STATUS PL-1) remain
  before Phase 6. GPU: none of the M1-M3 GPU settings exist yet (no GPU code in Phase 2); A1-3 (AVX-512 host) applies
  to any gate host change.

Item 8 result: no float64 leak or missing refusal on the contracted paths; two out-of-scope behaviours are more severe
than recorded (OPEN-30 mid-run abort, OPEN-31 whole-run abort from the KD-tree), both open with the human and not on
any gate path. Issues: A8-1 (minor), A8-2 (minor), A8-3 (note).

### 9. Process deviations (judged, not fixed)

- **P2-T2d final message lost; report written by the conductor from artefacts** (P2-T2d-oracle-keeper.md:3-4,
  STATUS.md:280-285). Judged acceptable: every number in the report matches PROVENANCE.json and cases.npz (item 7);
  what is lost is the agent's narrative and its cost. The conductor marked the report as reconstructed.
- **Sessions lost to the usage limit** (STATUS.md:280 "account switch after usage limit"). Only P2-T2d's message was
  lost; no work was redone from memory: the next session re-verified from files (manifests, self-checks) before
  continuing. No effect on evidence.
- **Test fixes during BUILD (D-062, D-063).** Handled by the ORCHESTRA s5 rule (ORCHESTRA.md:146): test-engineer
  tasks P2-T3c / P2-T3d, conductor approval, DECISIONS entries, re-freeze in their own commits (3c5ce019, d409b283,
  item 5); session 1 found no relaxed assertion (item 4). Root cause worth fixing: all three defects made the tests
  fail on the stubs for the wrong reason (a KelpLayout `__post_init__` refusal, `ast.walk(None)`, a double json
  decode), so "fails on the stubs" was recorded without checking that the failure came from the stub's
  NotImplementedError or the asserted condition (A9-1).
- **P2-B3 not spawned** (STATUS.md:304-306). Its target (whole kelpstep suite, conversion, wfield passing) was met at
  d409b283 by P2-B1 + P2-B2 + P2-T3d; its report items exist elsewhere (compile times P2-B1 report :19; 10-day test
  180.6 s, P2-V). Its brief's rule "TR3 room for a second object" was then checked by nobody before this audit
  (A2-3). A plan change, logged in STATUS but not as a DECISIONS entry. Judged acceptable (note in A9-2).
- **Co-Authored-By trailers contrary to CLAUDE.md:9.** Not only 8596d2b7: 19 of the 31 commits gate-P1..HEAD carry
  one, the engineering commits 187f02ac, 965efcb6, 88be519f, 8596d2b7 and 15 conductor commits 1e18278a..014b62d0;
  every commit gate-P0..gate-P1 (31) carries one too. The conductor's own commits stop after 014b62d0, the engineers'
  continue. Metadata only, no effect on code or evidence; rewriting published history is the human's call (A9-2).
- **Untracked oracle/_search_copy.tmp** (10,557 B, 2026-11-22 12:26, not git-ignored): a scratch copy of the P2-T2c S3
  search writing to another session's scratchpad. Not needed for provenance (the F-E script re-finds the S3 case
  bit for bit, PROVENANCE pins it, item 7). It is part of the tree fingerprint (harmless) and would be swept into a
  commit by `git add -A`. Removal by the human (agents may not rm) (A9-2).
- **Found by this audit: writes during VERIFY / GATE.** The conductor wrote the P2-A brief during the P2-V runs (P-8
  again, P2-V report "Out of scope"; harness fp changed during its run) and STATUS.md during the gate re-run; the
  session-1 audit wrote this file during the first `gates P2`. Each write invalidated a fresh run's fingerprint, made
  `gates()` re-run kelpstep per gate (A6-1), and one re-run collided with the auditor's scratch 10-day run and was
  OOM-killed (A6-2). The final P2 decision was taken on a dirty tree (STATUS.md uncommitted). A quiescence rule for
  VERIFY and GATE (no writes in the checkout, no other heavy process, clean commit) would have avoided all of it (A9-3).

Item 9 result: the deviations are recorded and none changed a contract, test outcome or gate value; three process
lessons. Issues: A9-1 (minor), A9-2 (minor), A9-3 (minor).

## Issues (items 1-9)

| id | severity | item | issue | evidence |
|---|---|---|---|---|
| A1-1 | minor | 1 | K10's cell-level test idea "the v1.17 M2 probe on the CPU build returns 0.0" and M1's static fastmath scan have no Phase 2 test; fastmath-off and no-contraction rest on review only (this audit re-ran the probe: 0.0). Not in tolerances P2, so no gate is short; a later planted `fastmath=True` in parcels.gpu.step would be caught only by the per-step bit-identical count (reported, not gated: abs 1e-6 m). | MERGE_SPEC v1.24 K10 test column; tests/contract/kelpstep/ (grep: no probe/fastmath test); tolerances.yaml:761 |
| A1-2 | minor | 1 | TR1 local coordinates (xi, eta) exist only inside the Numba kernel `_interp_nemo_cgrid_core`; no separately callable local-coordinate helper. Letter of TR1 met, spirit (a sampler "without editing the step") only if Phase 6 needs element + s alone (KELP's T-cell rule). Phase 4/6 contract step to note. | src/parcels/gpu/step/_cgrid.py:68-160; MERGE_SPEC v1.31 TR1 |
| A1-3 | note | 1 | "Same libm as KELP" holds because both envs are identical (numpy 2.5.4, numba 0.68.1, no SVML) on an AVX2 CPU. On an AVX-512 host NumPy may dispatch float64 cos to SIMD loops; fork and KELP still match each other per call site, but the stored p2 fixtures (built here) could differ by an ulp: the bit-identical count would drop below 100 % while abs 1e-6 m still passes. Re-generation or the CPU flags should be recorded with any benchmark/gate host change. | scratch envinfo run (both envs); MERGE_SPEC v1.24 K10 |
| A2-1 | minor | 2 | FILE source: `_check_w_file` compares only the record COUNT of the W file with the fieldset (`n != file_times.shape[0]`), not the time axis F3 asks for ("a W file whose time axis equals the fieldset's"); a W file of another month with 11 records passes; its `ti` argument is unused. FILE is not on any gate path. | src/parcels/kelp/run/_run.py:685-696; MERGE_SPEC v1.26 F3 |
| A2-2 | minor | 2, 3 | `read_tsw` refuses a land marker at k < nlev at every (j, i) for T and S; L3 / R6 limit the T/S refusal to element cells (1 <= j < ny, 1 <= i < nx). Stricter than contracted; moot on the Peru mesh (no wet cell in row 0 / column 0, scratch run), could refuse a valid crop with wet frame cells. | _run.py:462-467; MERGE_SPEC v1.7 L3, v1.26 R6 |
| A2-3 | minor | 2 | TR3: the per-record cache maps index -> RecordVelocity directly (`run.cache[idx] = rec`), so a sibling RecordTracer needs a change to `_record` and to the eviction loop (or a second dict with the same keys). Small, but not "can hold a second object per record" as written. For the Phase 4/6 contract steps. | _run.py:710-717, 755-757; MERGE_SPEC v1.31 TR3 |
| A2-4 | minor | 2 | Contract cell-level tests without a Phase 2 test: K1 (identity, FunctionType, RuntimeError), K2 ([user, KELP], [KELP, KELP], [KELP, AdvectionRK4_3D] -> ValueError) and K9 (monkeypatched `fieldset.UVW` never called). This audit probed K1/K2 by a scratch run (all as contracted); K9 holds by reading (the path reads U/V only via `face_velocities_from_sgrid`). tolerances P2 lists none of them as a gate quantity, so no gate is short; a regression would pass the suite. | grep tests/contract/kelpstep (no hit); MERGE_SPEC v1.24 K1, K2, K9 |
| A2-5 | note | 2 | K3 (8) says the SoA is filled "in particle_id order"; the code fills slots in ParticleSet data order and maps by id (`sorted_ids`). Identical for a fresh set (ids = arange); differs only in slot placement, never in values, if a set was reordered before its first execute. K3 (1) (a) reads `ds["lon"]` / `ds["lat"]` by name, not via the sgrid `node_coordinates` attribute; equal for nemo_to_sgrid output. | _run.py:579-580, 663-671 |
| A3-1 | minor | 3 | `read_tsw`: an inf or a non-fill value with abs > 1e30 raises from `decode_land` with "decode_land(T): inf or non-fill value ..." only; L3 requires the message to name variable, record and (k, j, i) (the velocity path does this, _conversion.py:270-273). Error text only. | src/parcels/kelp/_conversion.py:250-251; _run.py:461; MERGE_SPEC v1.7 L3 |
| A4-1 | minor | 4 | The failure paths are not exercised by G2.1: in all 11 per-step states every particle stays ALIVE (scratch check of `out_status`), and in the 10-day golden every one of the 10000 stays ALIVE to day 10 (scratch run of the trajectory). So "codes exact" in per_step and "codes identical at every matched time" in trajectory are non-discriminating on W10; OUTSIDE codes, reverted positions and sticky OUTSIDE are gated only by G2.2 F-E (3 steps, step function only) and through `execute` only by user_writes (4) (one S3 particle, 3 steps). A run-path bug in K5 (8) or in long-lived OUTSIDE slots would pass G2.1. Phase 3 / G3.x should add an execute-level case with failures over many steps. | ~/data/golden/p2/kelp_step/start_h*.npz out_status; scratch trajectory run; tests/contract/kelpstep/test_g21_trajectory.py:125-137 |
| A4-2 | minor | 4 | `p0lib.stats` drops non-finite values before median/p95/max (tests/contract/p0lib.py:388-393), and the trajectory tests assert finiteness only for ALIVE slots (test_g21_trajectory.py:119-121). A fork that wrote NaN into OUTSIDE positions would pass the day-1 / day-10 separation gate as long as the codes match; G2.2's position test also lets NaN through (`h > 1e-6` is False for NaN; `max(0.0, nan)` keeps 0.0, test_g22_status.py:120-127). Only per_step has an all-slots isfinite assert. Moot on the current data (A4-1: no OUTSIDE; scratch run: no non-finite fork position), not moot for later data. | tests/contract/p0lib.py:388-393; kelpstep/test_g21_trajectory.py:94-121; kelpstep/test_g22_status.py:114-127 |
| A4-3 | minor | 4 | G2.3 user_script_runs' "every status_code in parcels_deletions.csv is 51 or 60" is vacuous on the gate run: 0 deletions in the 1-day run (P2-V recorded n_deleted 0). The 51/60 visibility through a user kernel is shown only by user_writes (4) for code 60 (S3); code 51 is never seen by a user kernel in any test. The F5 "each record built once" counter (informative) is not implemented (P2-T3 / P2-T3b reports). | kelpstep/test_g23_user_script.py:153-161; P2-V results kelpstep/20261122T134041899548Z-9ad009fe18-main.json |
| A5-1 | minor | 5 | D-064 (2) (time_dir other than +/-1.0 -> ValueError) and (4) (find_elements -> -1 for non-finite points) were added after BUILD to match the merged code; no number, gate or tested outcome changed (D-054 letter met), but they define behaviour no test pins, and all D-054 clarifications (D-055, D-059..D-061, D-064) and D-058 are still unratified by the human. List them at the checkpoint; pin (2) / (4) by a test with OPEN-31 in Phase 3. | DECISIONS.md:677-694; MERGE_SPEC v1.24 K4, K5 (3); AST compare of the stubs d409b283 vs 9ad009fe (docstrings only) |
| A6-1 | major | 6 | `gates()` uses the record returned by `run_suite` without `reject_reason` (tests/check.py:305-307), and re-runs the suite once per gate when the previous fresh run is rejected. A gate can therefore PASS on a run during which the tree changed (13:50Z and 14:14Z kelpstep runs at 536f3614: tree_fp != tree_fp_end, used for G2.1 / G2.2 PASS rows), and the gates of one suite are judged on different runs (two invocations each chained 3 / 2 back-to-back 6-min, 3.3 GB runs; the third was OOM-killed). In Phase 2 only orchestra/ documents changed, so no gate value is in doubt, but the docstring's evidence rule (check.py:24-29) is not enforced on this path in any phase. Fix (test-engineer, ORCHESTRA s5): apply `reject_reason` to fresh runs, run each suite at most once per invocation; until then decide gates on a quiescent tree. | ~/.orchestra-results/kelpstep/*-536f36142b-*.json (fp and mtimes), gates-P2-536f36142b.json |
| A6-2 | minor | 6 | The machine lock is shared for every test run (lock.py:7-9, check.py:143) and agents' scratch runs take no lock; nothing budgets memory. kelpstep peaks at ~3.3 GB of a 7.9 GB VM; concurrent heavy runs are OOM-killed (dmesg: two python kills, 2.40 GB and 3.27 GB anon RSS). Only false FAILs and lost runs, no false PASS found. Phases 3-5 (bigger sets, GPU host memory) need a memory rule: heavy suites exclusive or a "mem" lock, gates run alone. | dmesg; free -m; kelpstep ...140342695428Z-536f36142b (exit -9, 0 tests) |
| A6-3 | minor | 6 | A killed run's record `{"exitstatus": -9, "tests": []}` passes `reject_reason` (it checks neither exitstatus nor an empty test list), so it is the "latest usable evidence" for that tree state and every later `gates` reports FAIL "failing=[] missing=all" without re-running; exitstatus is checked only for `tests: all` gates (check.py:324), so the row hides the -9. Fail-safe, but misleading and sticky. Reject exitstatus < 0 / not in (0, 1) and empty runs as incomplete; print exitstatus in every row. | tests/check.py:153, 197-223, 324; orchestra/bin/pytest_results.py (JSON written only at sessionfinish) |
| A6-4 | minor | 6 | `gates P2` checks the golden data only through the sha256 of tests/golden/MANIFEST.sha256; no kelpstep test re-hashes the p2 fixtures (golden_content re-hashes p0/kelp only), so an edited ~/data/golden/p2 file with the manifest unchanged would pass the gate; only `verify_manifests.py check` (OK at 536f3614) catches it. Also: the gates JSON is overwritten per phase and commit (the first FAIL decision is lost), and the P2-V report misreads the 1.30 s test duration as the script run time and omits that its harness record has tree_fp != tree_fp_end. Run verify_manifests with every gate decision and keep each gates JSON. | tests/check.py:111-113, 332; tests/contract/kelpstep/test_g21_golden_content.py:123-141; harness/20261122T132948051383Z-9ad009fe18-main.json |
| A7-1 | minor | 7 | Common mode: every Phase 2 reference is KELP (p0 golden, p2 fixtures) and the fork's search / interpolation are KELP's code, so G2.1 / G2.2 cannot reveal a KELP or shared-mesh-adapter defect (R-001 open). The only independent check of the step is planned for Phase 3 (G3.2b analytic, planar, R-006); the stock-Parcels P0-T6 golden is unused. Phase 3 should add at least one analytic or stock-Parcels comparison of the KELP path with spherical metrics and a partial cell. Cosmetic: kelp_edge PROVENANCE `decisions` lists up to D-059 while its clarifications are D-061's. | ~/data/golden/p2/*/PROVENANCE.json; RISKS.md R-001, R-006; grep tests/contract/kelpstep |
| A8-1 | minor | 8 | OPEN-30: setup checks whole steps of the run window and release times, not that dt divides the record spacing, so a run that passes setup can abort mid-run with "step endpoint past next snapshot" after output was written (probe: ValueError, slot unchanged; e.g. daily records, dt 6400 s, 10 days). Not on a gate path (dt 1200 s). Prefer OPEN-30 (a): refuse at setup. | src/parcels/gpu/step/_cpu.py:353-354; _run.py:646-673 (K3 (5)-(7)); scratch probe |
| A8-2 | minor | 8 | OPEN-31 is mis-described: a NaN / inf start does not give an "undefined cell index" but makes `kelp_rk4_step` raise `ValueError: 'x' must be finite` from scipy cKDTree for the whole call, i.e. one user kernel writing NaN aborts the run for all particles (v1.30 U4 expects S2 for that particle). find_elements returns -1 as D-064 (4) states. Correct OPEN-31 before the human decides; option (a) needs a finiteness mask ahead of the verbatim search. | scratch probe on 536f3614; src/parcels/gpu/step/_search.py:48, 170; _cpu.py:250, 466-467; DECISIONS.md:702-705 |
| A8-3 | note | 8 | For Phases 3-5: the per-mesh cache keeps ~1 GB (mesh + StepMesh) resident per process with no release path, mutable "by convention", keyed by (path, mtime, size); the step does 5 cKDTree queries per step from Python (0.16 s / 10k warm, ~12.5 s cold compile, P2-B1), and the GPU must re-implement exact-nearest search bit for bit (no cKDTree on the device); R-009's S3 knife-edge (+2.7e-5 / -6.6e-5 m) is the only S3 case and gates G2.2 and user_writes (4). | _run.py:509-531; P2-B1-numerics-engineer.md:19; kelp_edge PROVENANCE info.s3_sweep; RISKS.md R-009 |
| A9-1 | minor | 9 | The stub-failure record checks only that a test fails, not why: the three BUILD-time test defects (D-062 `__post_init__` refusal, D-063 `ast.walk(None)` and double json decode) all "failed on the stubs" for a reason unrelated to the stub, and surfaced only against real code. At freeze, classify each stub failure (NotImplementedError from the stub, or the asserted condition) and treat any other exception as a test defect. | DECISIONS.md:663-675; P2-T3b record kelpstep 20261122T122603264951Z-014b62d046-dirty-main.json |
| A9-2 | minor | 9 | Process hygiene: Co-Authored-By trailers in 19 of 31 Phase 2 commits (engineering 187f02ac, 965efcb6, 88be519f, 8596d2b7; conductor 1e18278a..014b62d0) and in all 31 Phase 1 commits, contrary to CLAUDE.md:9; P2-B3 dropped by a STATUS note without a DECISIONS entry; untracked, un-ignored oracle/_search_copy.tmp (scratch copy of the P2-T2c search) in the checkout. None affects code or evidence. | `git log gate-P1..HEAD`; STATUS.md:304-306; oracle/_search_copy.tmp |
| A9-3 | minor | 9 | No quiescence rule for VERIFY / GATE: the conductor wrote files during P2-V (P-8 again) and during the gate re-run, the audit wrote during the first `gates P2`, and a scratch 10-day run overlapped it. Result: invalidated fingerprints, chained re-runs (A6-1), an OOM kill (A6-2), a gate decided on a dirty tree. Add to ORCHESTRA: gates at a clean commit, no writes in the checkout and no other heavy process while VERIFY / GATE run. | P2-V-test-engineer.md "Out of scope"; harness ...132948051383Z-9ad009fe18 (fp changed); gates-P2-536f36142b.json (dirty true) |

## Verdict
**PASS-WITH-ISSUES** (P2 and P2a). 0 blocker, 1 major, 20 minor, 3 notes.

Basis: the step is KELP's code (search and interpolation verbatim, driver a faithful port) with the contracted CPU
math mode (item 1); the run path, the front-end hooks and the P2a refusals implement the contract rows, the stock path
is unchanged in values (items 2, 3); every test failed on the stubs or was shown failable, no BUILD-time test fix
relaxed an assertion, and the gate quantities are tested as tolerances.yaml says (item 4); manifests verify and every
contract change and re-freeze traces to D-048..D-064 with no number, tolerance or gate changed outside them (item 5);
the P2-V evidence at 9ad009fe is clean, unselected, complete and default-data, and HEAD 536f3614 differs from it only
in orchestra/ documents; at HEAD the 14:19:58Z kelpstep run (139 / 139, fingerprint stable) and the conversion /
wfield runs (161 / 161, 84 / 84) support G2.1-G2.3, G1.1a and G1.4a on single valid runs (item 6); the p2 fixtures were
built by unmodified KELP with pinned scripts and verified hashes, and the conductor-written P2-T2d report matches the
artefacts (item 7); no float64 leak or missing refusal on the contracted paths (item 8).

The major issue (A6-1) is in the gate tool, not in Phase 2's results: `check.py gates` accepts a run it started
itself without the fingerprint rule and re-runs a suite per gate. It did not produce a false PASS here (see above), so
it does not block the gate, but it must not be relied on again before it is fixed.

Before tagging gate-P2 (conductor / human):
1. Commit this report and STATUS.md, then run `verify_manifests.py check`, `check.py gates P2` and `gates P2a` at that
   clean commit with no other process writing in the checkout or running a heavy job (A6-1, A6-2, A9-3); keep the
   gates JSON files.
2. Human: ratify D-055, D-058, D-059, D-060, D-061, D-064 (A5-1); decide OPEN-30 (A8-1) and OPEN-31 with its
   corrected description (A8-2).
3. Phase 3 contract / test step: fix A6-1 and A6-3 in check.py (test-engineer); add an execute-level case with
   failures over many steps and all-slot finiteness checks (A4-1, A4-2), a code-51 user-kernel case (A4-3), the K1 /
   K2 / K9 and M2-probe tests (A1-1, A2-4), a test pinning D-064 (2) / (4) (A5-1), an independent (analytic or
   stock-Parcels) check of the KELP path (A7-1); carry A1-2, A2-3 (TR1 / TR3 room), A8-3 and R-009 into the Phase 4
   contract step; correct A2-1, A2-2, A3-1 in the code (integration-engineer, small).

Full issue list: the table above (items 1-4 by session 1, items 5-9 by session 2). Severity counts: major A6-1;
minor A1-1, A1-2, A2-1, A2-2, A2-3, A2-4, A3-1, A4-1, A4-2, A4-3, A5-1, A6-2, A6-3, A6-4, A7-1, A8-1, A8-2, A9-1,
A9-2, A9-3; notes A1-3, A2-5, A8-3.
