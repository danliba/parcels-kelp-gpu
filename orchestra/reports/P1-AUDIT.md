# P1-AUDIT — Phase 1 independent audit (gate-auditor)

Head audited: 1a228746 (main). Phase diff: gate-P0..HEAD (31 commits incl. HEAD, 85 files). Items 2-8 by P1-A2
(resume after the P1-A session died on a full disk); item 1 kept as written by P1-A (re-checked, unchanged).
Verdict: PASS-WITH-ISSUES (2 major, 12 minor; no blocker) — see "Verdict" and "Issues" at the end.

Scratch runs (outside the repo; nothing in the repository, in ~/data or in ~/.orchestra-results written): SCR = the
session scratchpad /tmp/claude-1000/-home-danliba-parcels-gpu/55a16c4f-cab6-4c3d-b60a-4a449e768aa2/scratchpad.
`git archive` exports of HEAD (SCR/head) and of the stub commit 8c2db46e (SCR/stub), each `git init`-ed so that
orchestra/bin/run selects its own src/ (ORCHESTRA_PIXI_ENV = the shared env); pytest run directly on
tests/contract/{conversion,wfield} (no results file written). Mutations applied in memory only by a pytest plugin
(SCR/plug/mutplug.py: inspect.getsource of one function, one snippet replaced, re-defined in the implementation
module, contract name rebound in interfaces); input mutations on a scratch golden root (SCR/plug/mkgolden.py ->
SCR/golden_mut, ORCHESTRA_GOLDEN).

## Checklist

### 1. Contract compliance (MERGE_SPEC v1.1-v1.9; seam v1.11-v1.21 non-contradiction) — done
Implementation read line by line against the contract rows:
- v1.1 H1 layout: `detect_layout` reads global attrs Iperio/Jperio/NFold and raises NotImplementedError naming the
  attribute (src/parcels/kelp/_conversion.py:95-105); `KelpLayout` regional only, pad_cols/pad_row False, c0 = ni = 0,
  shape = raw_shape (:30-64). H2 nodes are float64 copies of glamf/gphif (:134). H3 mapping j = yi+1, i = xi+1
  (:176-183). H5 elem_ji = argwhere(nlev > 0), np.nonzero order (:169). H6 face levels min rule on the full derived
  mbathy, last column/row own level (:149-152). H7 dtypes int64/int32/float64 (:169-172). OK.
- v1.2 velocity location: no index shift; SGRID path reads U[time, depth_center, y_center, x], V[..., y, x_center]
  (:260-265). OK.
- v1.3 V1 zw = r_[0, cumsum(e3t_1d)] (:142); depthw/gdepw_1d not used on the seam path. V2-V5 are Phase 2 kernel
  rows (no Phase 1 code). OK.
- v1.4 K1/K2: float32 raw widened once to float64 (:239); fluxes m^3/s; K3 constants are kernel (Phase 2). OK.
- v1.5 W1-W8: `w_from_continuity` follows W2 order exactly (sum, two in-place subtractions, mask multiply, reverse
  np.cumsum, one division; src/parcels/gpu/_wfield.py:195-201); W3 sign flip + zero at k >= nlev (:413-415); W4/W5
  `surface_fix` (:255-260); W6 `column_depth` = zw[nlev-1] + e3b, `interface_depth` d[nlev] = H (:205-224);
  `surface_fix` refuses d[nlev] != H, d[0] != 0, H <= 0 at wet columns (D-044, :246-254); `fixw_depthw_ps` /
  `fixw_h_bottom` / `fixw_reproduce` follow cells 4-7, 10, 12-14, 18 as written (:264-379), sequential sums (:293-294,
  :318). W8: enums carry no default and `w_at_seam` requires explicit members (:392-393); there is no run config yet,
  so "a config without the keys is refused" is not testable in Phase 1 (Phase 2 item). OK.
- v1.6 P1-P6: only the derived mesh is read (:127-139); `_partial_level` first k with |e3 - dzw| > 1e-4 dzw (:109-114);
  e3b = e3t_0[mb-1] wherever mb >= 1 incl. the frame (:155-157); e3t = dzw except e3t[nlev-1] = e3b (:160-162);
  volume = area*e3t (:273-275); fluxes (u*e2u)*e3u (:268-270). OK.
- v1.7 L1-L4: fill/inf/|x|>1e30 refused anywhere with (k, j, i) (:224-229); NaN at a wet face refused except on
  V[:, ny-1, :] (D-046 north-edge rule, :233-238); fill in U/V refused (:210-212); T/S/W fill (attribute or NC default)
  and NaN -> NaN (:202-208). L4 is satisfied by the fixture (item 5). OK.
- v1.8 binding: both interfaces.py end with `_bind_implementation` (src/parcels/kelp/interfaces.py:234-300; gpu
  :251-255); kelp 11 names, gpu 12 names as specified; implementations do not import their interfaces module or `kelp`
  (grep: no match); both `__init__.py` are empty (0 bytes). Under orchestra/bin/run `parcels.__file__`,
  `ki._implementation.__file__`, `gi._implementation.__file__` resolve to /home/danliba/parcels-gpu/src/... and
  `kelp` is not in sys.modules after import; no editable install / .pth points at another checkout. OK. (P1-A2: the
  scratch runs confirm the wrapper picks the selected checkout's src/: the stub tracebacks end in SCR/stub/src/...,
  the mutation log prints SCR/head/src/parcels/... as the patched module file.)
- Seam rows v1.11-v1.21: nothing in Phase 1 code contradicts them. v1.17 M1-M3/M5 (no fastmath, no contraction, no
  float32 arithmetic, sequential column scan) holds trivially for NumPy CPU code; v1.18 PK1/PK3 hold (above). Notes
  for Phase 4 in item 6.
Findings: see issues I1-1 (stale contract text), I1-2 (attribution header).

### 2. Tests can fail and exercise their claims — done
Stub-failure records (results files, read with a JSON parser; outcome counts, kexpr, pytest_cmd):
- P1-T3 stubs at f1eddeef dirty: conversion 20261121T213823909796Z 81 failed / 0 passed / 0 skipped; wfield
  20261121T213828861962Z 29 failed / 0 / 0 (also 213004, 213031, 213919, 213032, 213908: same counts). P1-T3b at
  408b9748 dirty: conversion 20261121T215632503498Z 87 failed / 0 / 0; wfield 20261121T215643784192Z 29 failed / 0 / 0.
  All exitstatus 1, kexpr None, pytest_cmd without selection. The results files hold no failure reason (the
  pytest_results plugin keeps outcome only), so "NotImplementedError" in the reports was not provable from them.
- Independent re-check: the tests at the stub commit 8c2db46e are byte-identical to HEAD's (`diff -r` of the two
  exports' tests/: no difference); src differs only by the two implementation modules and the two `__init__.py`.
  On SCR/stub: conversion 87 failed, wfield 29 failed, every one with a NotImplementedError traceback ending in
  src/parcels/{kelp,gpu}/interfaces.py (87 + 29 `: NotImplementedError` lines; SCR/stub_conversion.log,
  SCR/stub_wfield.log); none skipped, none passed. Baseline on SCR/head: 87 passed, 29 passed.
- P1-T0 old-check.py record: stated in orchestra/reports/P1-T0-test-engineer.md ("all 7 new tests FAILED on behaviour");
  no results file was kept for that run (the swap was manual), so it rests on the report. Not re-run (harness tests
  need scratch clones of the checkout); the 7 tests pass at HEAD (harness 20261121T223934533234Z-1a22874679, 52/52).
Tests vs tolerances.yaml P1 (read: tests/contract/conversion/*.py, wfield/*.py, p1lib.py, p0lib.assert_exact):
- Full raster, exactness: every G1.1 entry compares whole arrays with p0lib.assert_exact (float64 ==, NaN == NaN;
  tests/contract/p0lib.py:396-411); subsets of section 8 only reported (p1lib.report_subsets, p1lib.py:121-136). OK.
- Hard-coded tolerances equal the contract: test_g14_linear.py:14 REL = 8.9e-16 (tolerances.yaml:596);
  test_g14_fixw_day.py:20 REL = 1.1920929e-07 (tolerances.yaml:629), scale max(|b|, |W_merc|) (:627), abs 0. No
  allclose / isclose / rtol / atol / approx / xfail / skipif in the P1 tests (grep). One extra loose check,
  test_g14_linear.py:59 (monotonic correction, 1e-15 relative), is an additional assertion, not a replacement.
- True floor over the 4 combinations: test_g14_surface_floor.py:40-117 (H, d at every wet column; partial_bottom
  counted; w_at_seam k >= nlev == 0 for all four). Fix_W as written: test_g14_fixw_day.py (depthw_ps from the fork,
  wet points only, floor reported, NaN structure). OK.
- Input mutations (SCR/golden_mut: one float64 ulp in rec000 w_cont[3,15,13], flux_u[4,15,13], u[6,15,13]; two float32
  ulp in fixw W_fixed[5,19,211]; real golden sha256 unchanged = tests/golden/MANIFEST.sha256): conversion 4 failed
  (test_face_velocities_vs_fixture[0], test_fluxes_from_files_vs_fixture[0], test_face_fluxes_on_fixture_velocities[0],
  test_from_sgrid_equals_from_files_real_data[0]); wfield 3 failed (test_w_from_continuity_bitwise[0],
  test_fixw_reproduce_vs_golden_at_wet_points, test_golden_internal_consistency). The suites can fail now; the
  2-ulp change is caught by the 1-ulp fixw tolerance (not loosened).
- Code mutations (in memory, SCR/plug/mutplug.py), caught: M3 float32 W_eta in fixw_reproduce (fixw_day 1 failed);
  M4 cumsum(div/area) (continuity bitwise 2); M5 u*(e2u*e3u) (face_fluxes 5); M7 NaN at wet face zeroed (planted
  U-nan, V-nan 2); M8 no d[nlev] != H refusal (D-044 test 1); M9 H = zw[nlev] (true floor 1); M10 FILE without sign
  flip (file-residual 1); M12 _FillValue attribute ignored (synthetic T/S/W 3); M15 d[nlev] = zw[nlev] (5); M19 no
  k < nlev mask on div (4); M20 deta from k = 1 (2).
- Survivors (plausible wrong implementations that pass every test):
  M1 `w_at_seam(..., FIXW)` that only sets w[0] = 0 and skips the linear correction: wfield 29/29 passed. M21 the same
  with an arbitrary 1e-9*w[0] offset at interior interfaces: 29/29. The FIXW branch of w_at_seam is gated only at
  k >= nlev and at k = 0 (test_g14_surface_floor.py:110-114); correction_linear tests surface_fix, never w_at_seam.
  The implementation is correct by reading (_wfield.py:416-417 calls surface_fix), and the tolerance entry
  (tolerances.yaml:563-565) asks only for the floor, so the tests do what the contract says; the gap is in the
  contract coverage of the seam function -> I2-1.
  M6 north-edge NaN exemption applied to U as well, and M6b exemption extended to the last column and the first
  row: conversion 87/87. L3 allows the exception on V[:, ny-1, :] only; planted cases sit at interior faces
  (test_g11_land_decoding.py:136-138) plus one north-edge V face for non-NaN markers (:192-201) -> I2-2.
- Tests that never touch the fork once fixtures load: test_g14_fixw_day.py::test_golden_internal_consistency (golden
  self-check; it fails on the stubs only through the shared _prepared()). Acceptable as an input assumption, noted.

### 3. Manifests and edit history — done
- `python3 -I orchestra/bin/verify_manifests.py check` at 1a228746: "manifests OK", rc 0 (run twice, start and end).
- Commits since gate-P0 touching orchestra/contracts/: one, 8c2db46e (step 3 bundle: contract v1 with D-042..D-046,
  stubs, tests, golden manifest). tests/MANIFEST.sha256 re-frozen at 81897762 (P1-T0, D-025) and 8c2db46e (step 3,
  D-042..D-046); tests/golden/MANIFEST.sha256 at 8c2db46e (6 new p1 entries only, p0 lines unchanged; D-043);
  orchestra/bin/INFRA.sha256 at f4330f1a (verify_manifests.py scope + architect/oracle-keeper maxTurns; human-only
  files, recorded in orchestra/STATUS.md:160-162 as the human's v0.4 items, no D-number). No change to tests/ or
  orchestra/contracts/ after 8c2db46e (`git diff 8c2db46e HEAD -- tests orchestra/contracts`: empty).
- Numbers: `git diff -U0 gate-P0..HEAD -- tolerances.yaml`: in P0 only the text "1897" -> "1882" (two reason lines,
  audit I1-3, D-031); every other change adds the keys P1, P2, P4, P4b. gates.yaml: P0 / P2b unchanged; P1 and P4b
  added. No P0 tolerance number or gate changed; the P1 numbers (abs 0 / rel 0 everywhere, 8.9e-16, 2^-23) are those
  of the approved draft (D-042) per the change logs (tolerances.yaml:21-50); the later amendments are text only.
- Interfaces: src/parcels/{kelp,gpu}/interfaces.py are outside the manifests by design; protected by the guard
  (guard.py:38, architect only) and the branch check (verify_manifests.py:117). Changed only in 8c2db46e. The BUILD
  commits touch only their own module + `__init__.py` (4f9b2f40, 8895f8dc) or tools/ (10bf82b5).
- Approval of the post-approval amendments: D-044 (surface_fix refusal), D-045 (fixw_reproduce signature depthw ->
  depthw_ps, gated quantity redefined to the notebook's z), D-046 item 2 (L3 relaxed at 42 north-edge V faces) are
  contract changes made after the human's D-042 approval and approved by the conductor only ("listed for the human",
  DECISIONS.md:476-477, 487-488, 501-502). ORCHESTRA.md section 10 item 1 makes every contract change a human
  checkpoint. Judgement: each implements or reconciles an approved decision and changes no number or gate, so the
  content is defensible, but D-045 changes an interface signature and the meaning of a gated quantity and D-046 item 2
  relaxes a refusal: both needed the human; D-044 adds a refusal and is lower risk but still a contract change.
  D-046 item 1 (module names) was pre-approved by the human. -> I3-1.

### 4. check.py evidence hygiene — done
Read tests/check.py:64-345 at HEAD; evaluated `reject_reason` on the existing results at the current tree.
- Stale / other-commit evidence: rejected by commit + branch (check.py:204), tree fingerprint at start and end of the
  run (git diff HEAD --binary + untracked non-ignored names and hashes, :86-93, :221), config hashes of
  tests/conftest.py, tests/contract/conftest.py, pyproject.toml (:223-224), derived and golden manifest hashes
  (:225-227). At the current (dirty) tree every existing results file is rejected ("other commit or branch"; the
  1a228746 harness file: "tree fingerprint differs"), so `gates P1` would re-run all suites. Worktree results carry a
  different branch and are rejected.
- Partial evidence: -k / -m / -x / --lf / --sw / --deselect / --maxfail on the command line, PYTEST_ADDOPTS /
  PYTEST_PLUGINS, kexpr, non-default data variables: rejected (:208-219). Expected ids per gate prefix: missing,
  unexpected or non-passed ids FAIL (:304-322).
- Missing implementation -> FAIL, not SKIP-PASS: a missing implementation module leaves the stubs bound
  (interfaces.py:_bind_implementation returns None), so every test fails with NotImplementedError (item 2). A missing
  fixture makes p0lib.require skip the test; "skipped" is not in ("passed", "xfail") so the gate FAILs (:316). A
  missing interfaces module or an ImportError raised by the binding block (importorskip catches ImportError) skips the
  whole module: the per-test ids are then missing and the module node id is unexpected -> FAIL. xfail counts as pass
  (:316) but no P1 test uses xfail and the test files are manifest-frozen.
- P0 audit items: I4-1..I4-4 are implemented as above; I3-1 is closed by f4330f1a (tests/conftest.py and
  pyproject.toml now inside the tests manifest scope, verify_manifests.py:37-40) in addition to the check.py hash.
  Harness tests for these rules pass at HEAD (8 named tests in harness 20261121T223934533234Z-1a22874679, 52/52).
- Residual gaps (not fingerprinted): the pixi environment (pixi.lock is gitignored, .gitignore:42; a package upgrade
  between a suite run and `gates` would not invalidate evidence) and the data content itself (only the manifest files'
  hashes are compared; data integrity rests on running verify_manifests check before every gate, D-014). -> I4-1.
- State: no `gates-P1` run exists at the final commit yet (only gates-P1-f1eddeef56.json on the stubs, all FAIL as
  expected). G1.1 / G1.4 evidence exists at fce05fe0 (conversion 87/87, wfield 29/29; code identical to HEAD:
  `git diff fce05fe0..HEAD` touches only orchestra/), harness 52/52 at 1a228746. The GATE step must run
  `check.py gates P1` on a clean tree at the final commit.

### 5. Fixture provenance and independence — done
- Golden manifest: the 6 p1 files hash-match tests/golden/MANIFEST.sha256 (verify_manifests check; rec000.npz and
  fixw nc re-hashed by sha256sum: 635b180c..., 4f81df7e...).
- kelp_reader (~/data/golden/p1/kelp_reader/PROVENANCE.json): KELP commit e72e3b76, kelp-tracker 1.1.0 in the oracle
  env, script oracle/fixture_kelp_reader.py via run-oracle. Unmodified KELP verified: the oracle env's kelp is a
  non-editable install from git commit e72e3b76 (kelp_tracker-1.1.0.dist-info/direct_url.json) and all 49 kelp/ files
  match the wheel RECORD sha256 (scratch hash check); no .pth other than conda-site.pth. The script uses KELP's own
  reader (NemoReader.read_velocities, nemo_cgrid_w_from_continuity, _read_raster; fixture_kelp_reader.py:49-51) and
  asserts the f4 and default f8 readers agree bit for bit on u, v, w.
- fixw (~/data/golden/p1/fixw/PROVENANCE.json): Fix_W.ipynb cells 4-7, 10, 12-14, 18 with the notebook cell sources
  embedded; reads the RAW zgr mesh and the raw W file (oracle/fixture_fixw.py:28-29, 52-84), decodes the fill first
  (OPEN-5), imports no parcels module (grep). Independent of the adapter: the fork's fixw_depthw_ps / fixw_h_bottom
  read the derived mesh's copies of e3t_1d / e3t_ps / mbathy_raw, and the test checks golden mbathy_raw == derived
  mbathy_raw (test_g14_fixw_day.py:37). "As written" with one deliberate change (fill decoding before cell 12,
  MERGE_SPEC v1.7 L4, approved D-042 OPEN-5).
- R-001 common mode: the kelp_reader fixture and the fork both read the derived mesh
  /home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc (sha256 296c1ed8... in the provenance = derived
  manifest), so a derivation error would be invisible to G1.1. Mitigated by P0 G0.5 / G0.5b (derived vs raw) and its
  regression G1.2 (data 35/35 at fce05fe0); the fixw fixture (raw mesh) is a second, independent path for the
  vertical sums. Accepted risk as recorded (R-001).
- Provenance gap: both PROVENANCE.json record script_git_status "?? oracle/fixture_*.py" (untracked at
  24fa8328) and no script sha256; the committed scripts (8c2db46e) have mtimes 22:09:56 / 22:11:38 before the
  outputs (22:11:59-22:12:17) and no later change, which is circumstantial, not a hash proof. -> I5-1.

### 6. float64 / dtypes / error handling / GPU-long-horizon notes — done
- dtypes at HEAD: the conversion widens the float32 raw once (_conversion.py:239), all mesh products float64, levels
  int32, elem_ji int64 (:169-172); decode_land keeps the input dtype (float32 for T/S/W, tested); fixw_reproduce
  returns float32 after float64 arithmetic (_wfield.py:375-379); w_vd is float32(a) (tested bitwise). No float32
  arithmetic on the seam path when the inputs are float64. All dtypes asserted by the tests (item 2).
- Silent dtype acceptance (scratch probe, orchestra/bin/run): `w_from_continuity` with float32 fluxes returns a float64
  array whose values differ from the float64 path (the sums and cumsum run in float32 before the division by the
  float64 area); `surface_fix` accepts a float32 w. Neither checks its inputs' dtype, so a Phase 2 caller passing
  float32 fluxes would break v1.17 M3 ("no float32 arithmetic") without an error. -> I6-2.
- Real-data exposure: `_read_raw` reads with set_auto_maskandscale(False) (_conversion.py:244-249) and nothing checks
  the variable dtype or scale_factor / add_offset; decode_land on int16 values (packed -32767 etc.) returns them
  unchanged (probe: only a RuntimeWarning from the fill cast at :194). The W10 test files are unpacked float32 with
  _FillValue 9.96921e36 (checked), so only a packed real-forcing product would expose this: velocities would be read
  as raw integers. MERGE_SPEC v1.7 is silent on packing. -> I6-1.
- Error handling: L3 refusals in `_velocity_from_raw` name variable, record and (k, j, i) (:228-238); decode_land
  raises ValueError without location (by contract: it has no mesh); surface_fix / fixw_reproduce / loader raise
  ValueError on shape, floor, surface and schema errors (tested, incl. D-044). The T/S/W wet-point refusal is Phase 2
  by contract (v1.7 L3); the G1.3 report found 0 wet W points with a land marker in records 0-10.
- Long horizons / other domains: the north-edge NaN set is a property of the static masks (42 points at records 0 and
  10; P1-V extras), so it should be constant over a run, but nothing gates its count; fixw_depthw_ps has no interface
  50 (mbathy_raw <= 49 asserted for the Peru crop, test_g14_fixw_day.py:61-62) - a crop with a 50-level column would need
  a contract decision; `face_velocities` re-opens both files per record (fine for 30-day CPU use, a Phase 3 design
  point); the fixture loader needs about 1 GB (P1-T3 report).
- GPU notes for Phase 4 (v1.17 math mode, OPEN-14 (A)): continuity W must stay a sequential per-column reverse scan
  with one division per point (no parallel prefix sum) to keep G4.1 w_field bitwise; surface_fix
  `w - ((H - d)/H)*w0` (_wfield.py:258-259) and fixw `w_merc - t*deta` (:377-378) are FMA-contraction candidates
  (k = 0 and k = nlev stay exact either way, interior bits would not); the float32 cast of W must be round-to-nearest.

### 7. Report gates G1.3 / G1.5 completeness — done
Outputs in ~/data/derived/p1/reports/ (8 files, sha256 of both JSON = P1-T7 report table); the two .md are
byte-identical to orchestra/reports/P1-G1.3-w-comparison.md and P1-G1.5-mercator.md (cmp).
- G1.3 vs tolerances.yaml P1.G1.3 report_contents (:510-521): (1) maps of a, b, a - b at k = 0, 1, 2, 5, 10, 20, 30
  with depths zw[k] in the caption, record 0 and mean: present (P1-G1.3-maps-record0.png, -maps-mean.png; md lines
  13-18). (2) per interface median / p95 / max |a - b|, rms(a), rms(b), corr, p95/rms(b): present for record 0 and
  the mean (md 20-132), every record in the JSON `results`. (3) per region top layers, shelf, slope, deep and the
  river-mouth proxy with the exact label and the number of proxy columns (88): present (md 136-160), label in every
  table and map caption. (4) surface residual median / p95 / max per record and the map: present (md section 4,
  P1-G1.3-surface-residual.png). (5) column-integrated non-divergence of b: present (md section 5,
  P1-G1.3-nondivergence.png). (6) the four W7 combinations, one line each: present with numbers (w[0], cell and
  column divergence, rms difference, max below floor) but no sentence on consequences; the P1-T6 brief forbade
  proposal text (briefs/P1-T6-integration-report-scripts.md:13), so the consequence lines are left to the conductor's
  phase report. -> I7-2.
- The tolerances entry names the report as orchestra/reports/P1-G1.3-w-comparison.md "(+ .json with the raw
  numbers)" (:505; gates.yaml G1.3 note "Raw numbers next to it"); the JSON files (and PNGs) exist only in
  ~/data/derived/p1/reports/, none is in orchestra/reports/ (`git ls-files orchestra/reports | grep json`: 0). -> I7-1.
- G1.5 vs P1.G1.5 (:650-660): m1 (F and T, both directions), m2, m3, m4 (both ratios) each with max, (j, i), lat, lon;
  verdict table with the OPEN-9 thresholds; "max deviation" stated (m2 = 9.155e-05 at (0, 0)); verdict "yes". Complete.

### 8. Process deviations — done (judged, not fixed)
- D-026 (contract split into P1-T1a / P1-T1b after the architect hit maxTurns 40 with nothing written): process-only,
  scope unchanged, one human approval for both drafts (D-042). Acceptable.
- P1-T1c first session ended on an expired login with no edits; the rerun did the whole task (P1-T1c report lines
  3-4). No side effects found (contract committed once, 8c2db46e). Acceptable.
- D-043 fixtures approved by the conductor: extends the human's D-014 delegation (p0) to p1 on the conductor's reading
  of the human's 2026-11-21 instruction to work unattended through step 3 (STATUS.md:162-163); ORCHESTRA.md section
  10 item 2 makes golden approval a human checkpoint. The fixtures pass my checks (item 5), so the content is sound,
  but the delegation itself should be confirmed by the human at checkpoint 3. -> I8-1.
- Contract amendments after approval (D-044..D-046): see item 3 and I3-1.
- Parallel BUILD with a cross-dependency: the wfield tests call parcels.kelp.interfaces.decode_land
  (test_g14_fixw_day.py:32, test_g14_surface_floor.py:155), so P1-T5's worktree run was 22/29 on the decode_land stub
  (~/.orchestra-results/wfield/20261121T220054836752Z-fc562275a2-worktree-agent-a6518753d94fcadc5.json); the conductor
  merged T4 first and wfield was 29/29 at 6232a473. Handled correctly, but gates.yaml G1.4 note ("not the conversion
  layer, so the W task runs in parallel with G1.1") is inaccurate: G1.4 depends on G1.1 code. -> I8-2.
- Stale worktrees: .claude/worktrees/agent-a6518753d94fcadc5 (8895f8dc), agent-abf096105024caa74 (10bf82b5),
  agent-ad34b771bf7ad2f14 (4f9b2f40), all merged; branch worktree-agent-a249d608b22f8da81 (P0) without a worktree.
  Removal is the human's; no effect on evidence (worktree results carry other branch names and are rejected).
- P-8 (conductor wrote orchestra/briefs/P1-A-gate-auditor.md during VERIFY): later suites of P1-V fail the
  tree-fingerprint rule as evidence; recorded by P1-V; the GATE run re-runs them. Acceptable.
- Guard behaviour seen during this audit: the guard blocked `cp`/`sed` writes to scratch paths that contain /src/
  (rule /src/, absolute scratch paths included), and it resolved a relative path against the project root, not the
  shell's cwd, in its message; one earlier in-place `sed -i` on the relative path src/parcels/gpu/_wfield.py from the
  scratch copy's cwd was not blocked. No repository file was affected (verify_manifests OK, git status unchanged
  apart from this report), but the guard's handling of `sed -i` targets and relative paths after `cd` should be
  reviewed by the human (ORCHESTRA.md section 9). -> I8-3.

## Verdict
PASS-WITH-ISSUES. No blocker: the implementation follows the contract (item 1), the suites failed on the stubs and
fail now on single-ulp input changes and on 11 of 15 code mutants (item 2), manifests are OK and no tolerance number or
gate changed outside D-042 (item 3), check.py rejects stale, partial and other-data evidence and turns missing
implementations or data into FAIL (item 4), the fixtures come from unmodified KELP and Fix_W as written (item 5), and
both report gates are complete apart from the JSON placement and the consequence lines (item 7). Two major issues:
a test gap in the seam function w_at_seam(FIXW) (I2-1) and contract amendments approved by the conductor only (I3-1),
both for the human at checkpoint 3. The Phase 1 gate run itself (`check.py gates P1` on a clean tree at the final
commit) has not been made yet and is not covered by this audit.

## Issues
- I1-1 minor: MERGE_SPEC v1.7 L3 (orchestra/contracts/MERGE_SPEC.md:441) still says "the Phase 1 suite is frozen and
  does not record it yet; it is added at the next authorized change", but P1-T3b already added
  test_north_edge_nan_to_zero_count_recorded (tests/contract/conversion/test_g11_land_decoding.py:172-186). Stale text;
  also stale "CONTRACT ISSUE" note in the docstring at :125-127 and "(pending human)" in the change log of
  src/parcels/kelp/interfaces.py:12-13 (history line, acceptable).
- I1-2 minor: src/parcels/gpu/_wfield.py:1-33 carries KELP's BSD-3 notice for the reimplemented continuity integral;
  src/parcels/kelp/_conversion.py reimplements KELP's `_partial_level` / face-level / nlev rules (:109-172) without a
  notice. Licence/attribution consistency for the human to judge (no contract row covers it).
- I2-1 major: `w_at_seam` with `WSurface.FIXW` is not checked at interior interfaces 1..nlev-1; a w_at_seam that zeroes
  w[0] without the linear correction passes all 29 wfield tests (mutants M1, M21). Contract entry
  tolerances.yaml P1.G1.4 surface_and_floor_zero (:563-565) gates only k >= nlev for w_at_seam; correction_linear
  (:588-605) covers surface_fix only. Not a defect of the current code (_wfield.py:416-417); a regression or the
  Phase 2/4 port of the seam function would not be caught by G1.4. Needs a contract amendment (w_at_seam(FIXW) ==
  surface_fix(w)[0] bitwise, all points) before w_at_seam is used at the seam.
- I2-2 minor: the L3 north-edge exception is not pinned to V: exempting U[:, ny-1, :] (and the first row / last column)
  from the NaN refusal passes all 87 conversion tests (M6, M6b). Real W10 data has no such NaN, so only corrupted or
  other forcing would expose it.
- I3-1 major (process): contract amendments D-044, D-045, D-046 item 2 were made after the D-042 approval with
  conductor approval only, against ORCHESTRA.md section 10 item 1 (DECISIONS.md:472-502); D-045 changes an interface
  signature and the gated quantity's definition, D-046 item 2 relaxes an L3 refusal. No number or gate changed. Needs
  explicit human ratification at checkpoint 3.
- I4-1 minor: gate evidence does not fingerprint the pixi environment (pixi.lock gitignored, .gitignore:42) or the data
  content (manifest-file hashes only, check.py:225-227); relies on verify_manifests check being run before `gates`
  (D-014).
- I5-1 minor: p1 fixture PROVENANCE.json has no sha256 of the producing scripts (untracked at generation); the link
  to the committed oracle/fixture_*.py rests on mtimes.
- I6-1 minor (real data): packed forcing (int16 + scale_factor / add_offset) would be read unscaled and accepted
  (_conversion.py:244-249, decode_land :198-216); add a dtype / packing refusal to the Phase 2 contract.
- I6-2 minor: w_from_continuity and surface_fix accept float32 inputs silently and then compute partly in float32
  (scratch probe); a dtype check (or a contract row) is needed before Phase 2 wires them to the reader (v1.17 M3).
- I7-1 minor: the G1.3 / G1.5 JSON (and PNGs) are not next to the .md in orchestra/reports/ as tolerances.yaml:505,
  :648 and the gates.yaml G1.3 note say; they exist with matching sha256 in ~/data/derived/p1/reports/.
- I7-2 minor: G1.3 content (6) gives one numeric line per W7 combination but no consequence sentence (by the P1-T6
  brief); the conductor must add the consequences in the phase report.
- I8-1 minor (process): D-043 extends the p0 golden-approval delegation to p1 on the conductor's reading of a human
  instruction; human confirmation at checkpoint 3.
- I8-2 minor: gates.yaml G1.4 note says the W task does not depend on the conversion layer, but the wfield tests use
  parcels.kelp.interfaces.decode_land (P1-T5 worktree 22/29 before T4 was merged).
- I8-3 minor (infra, human): the guard did not block one in-place `sed -i` on a relative src/ path in a scratch copy
  while it blocked `cp` to scratch /src/ paths and resolved relative paths against the project root; review the
  guard's parsing of `sed -i` and of relative paths after `cd`.
