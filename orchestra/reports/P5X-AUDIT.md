# P5X-AUDIT: Phase 5X audit (gate-auditor)

Brief: orchestra/briefs/P5X-AUDIT-gate-auditor.md. Merge commit under audit: f323902c (gates P4a, P4, P5a, P5, P5b, P5c
run in the detached worktree ~/bench-runs/p5x-gates). Previous gate tag: gate-P5 (2a8334c4). Repository HEAD at audit
start: a5412389 (main later moved to aa159866). `git diff --stat f323902c main` touches only orchestra/ bookkeeping
(DECISIONS, STATUS, briefs, T8 report, PHASE-P5X generated files). `git diff --stat 2f04fcd3 f323902c -- . ':!orchestra'`
is empty, so the merge commit equals the trial-merge branch outside orchestra/.

What the auditor ran (no suite or gate was run):
- `python3 -I orchestra/bin/verify_manifests.py check` -> "manifests OK" (exit 0).
- Read-only scripts over ~/.orchestra-results JSON files, gates.yaml, fixture PROVENANCE.json and checkpoint metadata.
- One scratch mutation script on a `git archive f323902c tests bench oracle` copy outside the repository (no data, no
  GPU): it imports the frozen test_g23d_parity_refusal.py and runs its WD7 scan on planted edits.
- One 30 s clock probe (time.perf_counter vs time.time).

**Auditor's reading (the conductor judges): PASS-WITH-ISSUES.** 0 blocker, 1 major, 7 minor, 10 notes. Every P gate of
P4a-P5c was decided on complete, clean, canonical evidence at f323902c; no tolerance or gate was loosened beyond
recorded human decisions; the T7 switch follows TF / WD5 / WD7 / CL1-CL5 / D-265; the WD2 build follows WD2 / WD3 /
PX1 / E-W1 with resume exempt and the default unchanged. The major item is a fixture-portability defect (F-G2's
checkpoint records a laptop-only mesh path) that is not recorded anywhere and would make P5b fail on the RTX 2060
desktop.

## Checklist

### 1. Tolerances (tolerances.yaml / gates.yaml, gate-P5..f323902c)
- gates.yaml: only additions (group P5c, gates.yaml:1648-1700; comment pointers and change-log text). No existing gate,
  kind, suite, test prefix or gpu flag changed (non-comment diff = the P5c block only).
- tolerances.yaml: the non-comment diff has no removed line; only new entries:
  - P5c.G1.4c / G1.4d `wc_equals_w_fixed` abs 5.0e-9 m/s, rel 0 (tolerances.yaml:4647, 4763), and
    `exclusion_still_needed` / `residual_detected` abs 5.0e-9 (4684, 4708, 4782): D-254 (OPEN-120 (a), 1.0e-9) amended by
    D-257 (DECISIONS.md:3817), written by P5X-T4b (D-258).
  - `wc_surface_zero` / `wc_floor_zero` abs 0, rel 0 (4594, 4614, 4722, 4741): D-254 (OPEN-121 (a)), kept by D-256.
  - `cpu_gpu_identity` abs 0 (4790); G2.3d `parity_refusal`, `residual_users_listed` abs 0 (exact).
  - P4.G4.5 `tm2_cross_check` rel 0.05 (tolerances.yaml:2301-2312): a real loosening of TM2 (was strict
    event_s <= host_s), approved by the human in D-234 (1) (DECISIONS.md:3578). It is outside the brief's D-list but is
    a recorded human approval. The test reads it (test_g45_launch_time.py `T_TM2 = G.tol("tm2_cross_check", "G4.5")`).
    At f323902c the gate did not need it: tm2_max_ratio = 0.988, tm2_n_ratio_ge_1 = 0 (gpu/0000000021 extra).
- Tolerances through code: test_g14c_wc_gate.py:47-61 and test_g14d_wc_gate_gpu.py:48-62 read every number from
  tolerances.yaml P5c and assert rel == 0; the only typed numbers are the WC4/WC5 asserts `abs_sf == 0.0`
  (test_g14c:271-272), which equal the approved entry. No hard-coded rtol / atol was added in tests/contract
  (grep of the contract diff).

### 2. Tests vs contract (T7 switch, P5c tests)
- Helper split (WD5, TF16, CL3): p2lib.PARITY = continuity + residual + parity = true, DEFAULT = continuity + fixw,
  parity_config / default_config, record_velocity (RESIDUAL) + record_velocity_fixw (p2lib.py at f323902c);
  _gpulib.gpu_run_env writes the default pair and PX5's edge_codes passes `**p2lib.PARITY` (test_g41_edge_codes.py:48,
  65); _rl.run_env, _bl.write_cfg, _out.default_cfg, _asynclib, _boundarylib RUN_CONFIG all write fixw.
- CL4 (a): _g42lib.records01, _streamlib.cpu_record_m31 / m31_slots and test_g41_bio_hook._records switched to FIXW;
  test_g43_time_blend fk4_2 uses record_velocity_fixw; it still reads F-C blend only for alpha / dt / dt_to_next (TF7).
- CL2 (a): test_g33_resume's other file is default_config with w_source = "file" + w_file (test_g33_resume.py:62-65);
  the C6 assertion checks "w_source=file" is absent.
- Metadata asserts (TF28, TF30): test_g32a_schema o7, test_g33_checkpoint_file ck9, test_g33_resume -> "fixw".
- Fixtures (TF9-TF14, TF27, TF29, TF37, TF40-TF44): F-C2 via G.cref2 / FC_TRAJ / FC_CKPT, F-W2 and F-G2 in _streamlib
  (FW_DIR, FG_DIR), F-B2 in _boundarylib. Remaining F-C readers are W-independent or PX5 (per_step, parity_api,
  edge_codes, find_elements, records/order.json, F-C PROVENANCE): consistent with TF7, TF8, TF11.
- No test weakened: every removed line of the contract diff is a config / fixture-path / message change; no assert was
  dropped without a replacement; no skip / xfail / importorskip added in tests/contract; no expected id removed
  (expected_ids diff: gpu 271 -> 274, wfield 86 -> 92, kelpstep 295 -> 316, additions only). The one semantic addition
  to an old test, `parity = true` in test_g23_run_config's FILE + RESIDUAL round-trip file, is forced by WD2 / WD3.
- WD6 test: test_g23_run_config::test_unknown_key_message_lists_parity (the T7c1 duplicate in g23d was removed before the
  freeze; it never entered expected_ids).
- G2.3d scan (WD7 + CL1, CL3, CL5, D-265): ALLOWED (test_g23d_parity_refusal.py:229-250) is narrower than T5's frozen
  list (dropped the `tests/contract/wfield/` prefix, _g42lib, _streamlib, oracle/fixture_fixw.py and the `oracle/p5x/`
  prefix; names CL1 / CL5 files). FUNCTION_LEVEL (253-256) implements CL3. Planted cases (387-461) cover text, mapping,
  keyword, enum, helper, import, record_velocity, step_inputs, every loader name and the FIXW callers of D-265.
  Scratch mutation run on an archive copy (outside the repo): clean tree 0 offenders; parity_config in _rl.run_env,
  PARITY in _gpulib.gpu_run_env (reported as "line 222 in gpu_run_env"), "RESIDUAL" in _streamlib.m31_slots and a
  residual mapping in _bl.write_cfg were each caught; `w_surface="residual"` as a literal keyword caught; a surface held
  in a variable (`s = "residual"`) NOT caught, which is exactly PL-8 (STATUS.md:394, D-265).

### 3. src: WD2 (P5X-I3, e50b654b; f323902c src/parcels/kelp/run/_run.py)
- `parity` added to _CONFIG_KEYS (l. 117); resolve_run_config checks bool-not-int and refuses parity = true with a
  non-residual surface, does not store it, does not refuse residual (l. 177-183). load_run_config (case (ii) only)
  refuses residual unless the file's own `parity is True`, message = E-W1 text of WD2 verbatim (MERGE_SPEC.md:4998),
  and logs one WARNING with the WD2 text (l. 244-252). FILE + FIXW unaffected (WD3); FILE + RESIDUAL refused like
  continuity + residual.
- Resume exempt: _io.py:632 resolves the saved config through resolve_run_config only; G2.3d's resume case and
  test_g33_resume pass.
- Default unchanged: `mapping.get("w_surface", WSurface.FIXW)` / CONTINUITY; G1.4c WC1 test passes.
- No other src file changed in gate-P5..f323902c (`git diff --stat gate-P5 f323902c -- src` = _run.py only):
  no kernel, device, math-mode or dtype change.

### 4. Evidence
Six gate files ~/.orchestra-results/gates-{P4a,P4,P5a,P5,P5b,P5c}-f323902c26.json: commit f323902c26, dirty false, mode
canonical, tree_fp = sha256("") (clean tree); every P row failing / missing / unexpected / xfail_outcomes empty. Each P
row cites one suite record at f323902c: harness/0000000018, kelpstep/0000000019, runloop/0000000020, gpu/0000000021,
output/0000000022, stream/0000000023, wfield/0000000024. Each record: kexpr null, order collection, dirty false,
tree_fp == tree_fp_end (clean), data_env all null, orchestra_env all null, self_checks fork_origin
/home/danli/bench-runs/p5x-gates/src/parcels/__init__.py with fork_from_checkout true, prefix the default env, golden
manifest sha 389e1960 = current tests/golden/MANIFEST.sha256, derived manifest sha 9f5892ce = current. Outcomes: 77,
314 + 2 failed, 187, 274, 85, 185, 92 passed; 0 skipped in every suite. The stream -k record 0000000017 (oracle-env
check, D-264) is not cited by any gate. kelpstep exitstatus 1 = the two test_g21_golden_content tests only (see 6).
G1.4c reported numbers: month max |W_surface| = 0, floor = 0, max |W - ref| = 1.19763e-9 m/s at record 9 (41, 358, 235)
= the T5 dry run; X-R4E minimum per-column max 1.637e-7 m/s; residual W detected on every record (wfield/0000000024
extra). G1.4d: same maxima on slot.w, total_n_differ CPU vs GPU = 0 (gpu/0000000021 extra).

### 5. Golden
tests/golden/MANIFEST.sha256 holds 32 `p5x/` lines (F-C2 5, F-W2 8, F-B2 5, F-G2 14); `verify_manifests check` OK;
~/data/golden/p5x is immutable (lsattr `i`). D-260 rule (all self-checks pass and W surface / floor exactly 0) vs
P5X-O1b report: all self-checks PASS, W surface / floor 0.0 (fork-computed, common-mode caveat stated). F-G2
PROVENANCE.json: self_checks_all_ok true; day10 run 2 = run 1 bitwise; day10 vs F-C2 h max 1.97e-10 m, v max 3.98e-13 m
(P4.G4.1 day10 max 10 m / 1 m); restart i2 = U (31 members); C6 lines and checkpoint meta fixw; rng files sha256 equal
F-G's. See N3 for the F-R wording and N4 for F-C2's checkpoint sha.

### 6. Known issues recorded
- test_g21_golden_content (2 tests) fails at f323902c (kelpstep/0000000019: `PosixPath('/home/danliba/...') ==
  PosixPath('/home/danli/...')` and "PROVENANCE inputs do not list mesh/PSY4V3R1_peru_mesh_mask.nc", both path-prefix
  text). The file is selected only by P2 G2.1 (gates.yaml P2), by no gate of P4a-P5c. Recorded: D-264
  (DECISIONS.md:3893-3901), PL-6 (STATUS.md:388), STATUS.md:6 and :10 (separately from real failures).
- Oracle env installed (STATUS.md:9; stream/0000000017: 4 test_g53_stock_readable tests passed at f323902c; D-264 said
  "three", the -k expression matches four). PL-7 (STATUS.md:391), PL-8 (STATUS.md:394) recorded.
- Not recorded: M1 (F-G2 checkpoint path) and m5 (path failures not in the generated gate tables).

### 7. Process
- T7 attempt 2: the first agent resumed by itself after its 120-turn stop and worked in parallel with T7c1 in the same
  main checkout (P5X-T7-test-engineer-attempt2a.md conductor note); duplicate WD6 test, resolved by T7c2; the conductor
  committed 28c80d72 while the first agent's output run (output/0000000007, labelled a7c7f1a2) was running, which caused
  its test_o8 failure. None of these records is gate evidence. See m6, m7.
- D-263 amendment (rerun runloop if T7c1 touched a runloop file): T7c1 changed only test_g23d (kelpstep), so no rerun was
  due; the clean runloop at f323902c (runloop/0000000020) is 187/187.
- P5X-I3 heredoc deviation (P5X-I3-integration-engineer.md "Deviation"): e50b654b touches only
  src/parcels/kelp/run/_run.py (+36 / -4); content checked under item 3. Note only.

### Other checks of the audit format (ORCHESTRA.md section 8)
- Stub failures / can fail: G2.3d failed on the pre-WD2 code as the contract says (kelpstep/0000000003, 0000000005,
  0000000008: 12-13 G2.3d tests failed, 'unknown key parity' / no refusal; the scan, default, FILE + FIXW and resume
  cases are regression guards that pass on both sides by design). G1.4c / G1.4d are specified to PASS on today's code
  (WC12); their ability to fail is the WC8 (2) residual check (passes, i.e. residual W fails the gate on all 31
  records) and WC8 (1) (X-R4E columns > abs on every record). The WD7 scan's ability to fail: scratch mutation above.
- float64 leaks / GPU math mode: no src change outside load_run_config; WC11 unchanged; G4.3 (ptx / source scans, math
  probes) and G4.3a (dispatcher options) passed at f323902c.
- Fork import: every gate record imports parcels from the gate worktree (self_checks above); child scripts inherit
  check.py's PYTHONPATH.
- Real data / GPU / long horizon: see M1, m2 (device-specific F-G2), m4 (clock skew), N6 (G4.2c order not repeated).

## Issues

| id | sev | item | summary | evidence |
|---|---|---|---|---|
| M1 | major | 5, 6 | F-G2's checkpoint restart_i/i1_ckpt.npz records config.mesh_path `/home/danli/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (laptop user), while F-C2's ck_day5 and the older fixtures record `/home/danliba/...`. P5b G4.2d legacy_checkpoint resumes F-G2's i1_ckpt through ck13_driver without a mesh override, and resume_from_checkpoint fails CK11 (3) when that file does not exist. On the RTX 2060 desktop (user danliba) G4.2d will fail unless /home/danli exists there; the same failure mode, in the other direction, is on record: the first laptop gpu run had 24 failures "mesh file '/home/danliba/...' does not exist". PL-6 covers only test_g21_golden_content; this one is not recorded. No effect on the f323902c gates. | checkpoint meta read by the auditor (kio.read_checkpoint); tests/contract/stream/test_g42d_builtin_lifetime_gpu.py:206-248; tests/contract/runloop/scripts/ck13_driver.py:72; src/parcels/kelp/io/_io.py:622-624; gpu/0000000001 extra (test_g41_resume rd2 messages); STATUS.md:388 (PL-6) |
| m1 | minor | 3 | WD6 names the docstrings of resolve_run_config / load_run_config in src/parcels/kelp/run/interfaces.py; those were not updated: they do not list `parity`, the E-W1 refusal or the WARNING, and still say "Parity runs never rely on these: they pass continuity and residual explicitly (v1.25 C5)". P5X-I3 updated the _run.py docstrings instead (interfaces.py is architect-owned, so I3 could not; WD6 assigns the edit to the integration-engineer). Documentation only; no test reads it. | MERGE_SPEC.md:5002 (WD6); src/parcels/kelp/run/interfaces.py:147-170, 175-209; orchestra/bin/verify_manifests.py:44; P5X-I3-integration-engineer.md "Docstrings" |
| m2 | minor | 5 | F-G2 was built on the GTX 1060 (sm_61); G4.2b (P5a) is a bit-for-bit regression lock against F-G2 "same device, same build options". On the RTX 2060, G4.2b compares with a fixture from another device; whether the day10 run is bitwise equal across the two cards is unknown (P5X-O1's RTX 2060 F-G2 is lost; only the day10-vs-F-C2 maxima, 1.97e-10 vs 2.0e-10 m, were compared). Not recorded as a risk. | ~/data/golden/p5x/gpu_ref_fixw/PROVENANCE.json gpu_environment (GTX 1060, cc 6.1); test_g42b_reference_identity.py:1-10; P5X-O1b-oracle-keeper.md F-G2 section |
| m3 | minor | 1, 4 | WD4's one-line label "a first view on uncorrected W (continuity + residual), not official (D-250, D-251)" is absent wherever the benchmark results are quoted: README.md (l. 29 says "First view ... not an official benchmark" only) and the R-gate perf reports P5-G5.6-bench-case2.md, P5-G5.8-soak.md, P5-G5.9-profile.md (0 hits). These reports are the evidence of gates G5.6, G5.8, G5.9 at f323902c. | MERGE_SPEC.md:5000 (WD4); grep "first view on uncorrected" README.md orchestra/perf/*.md = 0 hits; gates-P5-f323902c26.json |
| m4 | minor | 4, real hardware | On this WSL2 laptop perf_counter and the wall clock disagree by about 8 %: consecutive gate records (time_utc of the next record minus this record's time_utc) are 0.926 x elapsed_s (kelpstep 939 s vs 1,014 s; runloop 4,243 s vs 4,582 s; gpu 1,061 s vs 1,137 s; stream 1,294 s vs 1,380 s), and a 30 s probe gave time.time 27.44 s vs perf_counter 30.00 s (clocksource hyperv_clocksource_tsc_page). One of the two clocks is off; every perf_counter duration on the laptop (elapsed_s, G4.5 host timings, TM2 host_s, benchmark seconds), or every wall-clock stamp, is not comparable with desktop numbers. Not a correctness issue; relevant to D-260's hardware-only timing rule. | ~/.orchestra-results/*/00000000{18..24}-*.json (time_utc, elapsed_s, file mtimes); auditor probe /tmp/claude-1000/s/437209043578/scratchpad/clk.py |
| m5 | minor | 6 | D-264: "Gate reports list these two separately from real failures." STATUS does (STATUS.md:6, :10), but the generated gate tables (orchestra/reports/PHASE-P5X.gates.generated.md) show PASS for G2.1b, G2.3b, G2.1c, G2.3c, G2.3d on a kelpstep record with exitstatus 1 without mentioning the two failures; PHASE-P5X.generated.md says "No gate results for P5X yet". The phase report should carry the line. | DECISIONS.md:3901; orchestra/reports/PHASE-P5X.gates.generated.md; gates-P4a/P5a/P5b/P5c rows exitstatus 1 |
| m6 | minor | 7 | Guard workaround in T7 attempt 2: bash lines naming the golden path or bench/ were blocked by the test-engineer guard, and the agent wrote its tests/ edit scripts with the Write tool and ran them. The 2026-12-03 standing rule says refusals are not worked around and scratch scripts are never used for writes to protected paths (tests/ included); the workaround is recorded only in the attempt2a report ("conductor: reported to the human"), not in the STATUS refusal record. Outcome checked: 0a91ac2b touches only tests/contract, expected_ids, the tests manifest and reports; no bench/ or golden change; manifests OK. | P5X-T7-test-engineer-attempt2a.md "Out of scope, noticed"; STATUS.md 2026-12-03 STANDING RULE / RULE (near l. 2026-2034); git show --stat 0a91ac2b |
| m7 | minor | 7 | Two test-engineers edited and ran suites in the main checkout at the same time, and the conductor committed to main during their runs: output/0000000007 is labelled a7c7f1a2 but HEAD moved to 28c80d72 mid-run (test_o8 failed), runloop/0000000006 and kelpstep/0000000008 have tree_fp != tree_fp_end. The T7 "stub" classification rests on these mixed records. Gate evidence is unaffected (clean worktree, single records). | ~/.orchestra-results/output/0000000007, runloop/0000000006, kelpstep/0000000008 (tree_fp vs tree_fp_end); git log 28c80d72 (09:17:36 -0500); P5X-T7-test-engineer-attempt2a.md |
| N1 | note | 2 | WD7's allow-list is file-level for PX5 / KX test files (test_g21_soa, test_g23_run_config, test_g21_trajectory, ...): a fixw-switched part inside one of them (e.g. test_g21_soa item (4)) could go back to residual without the scan noticing. Consistent with WD7's wording; PL-8 covers the variable case. | test_g23d_parity_refusal.py:229-235; MERGE_SPEC.md WD7 |
| N2 | note | 3 | The WARNING goes to logger `parcels.kelp.run` (WD2 says "the `parcels` logger"); it propagates to `parcels` and the test checks the root name. | _run.py:249 (f323902c); test_g23d_parity_refusal.py:145 |
| N3 | note | 5 | D-260's GPU stop rule says "rng sha256 equal to F-G and F-R". F-G2's g1 / g2 equal F-G by sha256 but not F-R (847,662 / 875,757 of 10^6 bit-identical, max rel 4.9e-16, libdevice; h, u1, u2 equal F-R). The generator's check is a tolerance check, F-G had the same property, and the O1b report states it; the human approved in D-262. Literal wording not met. | gpu_ref_fixw/PROVENANCE.json self_checks.rng_vs_F_R; DECISIONS.md:3850-3851, 3870-3878 |
| N4 | note | 5 | F-C2 resume/ck_day5.npz sha256 587bfd0e differs from P5X-O1's 312eecc9 (desktop build, now lost); traj and slots shas equal P5X-O1's. The O1b agent attributes it to embedded metadata; members were not diffed and cannot be now. | P5X-O1b-oracle-keeper.md F-C2 section; tests/golden/MANIFEST.sha256 p5x/cpu_ref_fixw/resume/ck_day5.npz |
| N5 | note | perf | No 5X change can move the numbers of the R-gate reports (P4-G4.6, P4-G4.7, P5-G4.2c, P5-G5.2, P5-G5.6, P5-G5.8, P5-G5.9): all were measured before 5X (commits 08b282fb, 0e61dbeb, 4e8eb57e, 8afbc759, 425a16e1 / eebdf70c), and the only src change is in load_run_config (setup, outside the step loop). bench/case2.py gained opt-in --split / --profile / --setup-split / --load-log (P5X-I1 / I2, off by default); P5-G5.6-bench-case2.md gained information-only sections (P5X-P2, stock part C). A re-run of bench/case2.py, soak.py or profile_g59.py as written is now refused by WD2 (they write residual without parity), as WD4 intends; a re-run with fixw would add the per-record surface-fix pass of the W kernel (TF39, expected negligible). | git diff --stat gate-P5 f323902c -- src bench orchestra/perf; bench/case2.py:1871, bench/soak.py:892 |
| N6 | note | 4, perf | R gate G4.2c (reversed order, AC4) cites the P5 report (0e61dbeb, desktop). The 50-file test switch and the GTX 1060 were not run in reversed order at f323902c. | orchestra/perf/P5-G4.2c-order.md:1-20; gates-P5a-f323902c26.json G4.2c |
| N7 | note | 2 | TF39 asks the test-engineer to report any change of G4.4 / G4.5 limits after the fixw switch (GS1 child now fixw); the T7 report gives no before / after VRAM or launch numbers (also not comparable across the two GPUs). | MERGE_SPEC.md:5064 (TF39); P5X-T7-test-engineer.md |
| N8 | note | 6 | The "GPU suite 274/274 on this card" in D-260 is two records: gpu/0000000001 (8be8d1c0, 250/274, 24 failures from the missing /home/danliba link) and a -k rerun of those 24 (gpu/0000000002). Pre-5X and not gate evidence; gpu/0000000021 at f323902c is one clean 274/274. | DECISIONS.md:3841-3842; ~/.orchestra-results/gpu/0000000001, 0000000002 |
| N9 | note | 2 | G2.3d test names differ from the contract's list (test_residual_file_refused, test_parity_flag_accepted_with_warning, ...); the content covers every listed case and more (20 ids). | MERGE_SPEC.md test list after l. 5080; expected_ids/kelpstep.json |
| N10 | note | 7 | Housekeeping: worktrees ~/bench-runs/p5x-i3-merge (branch p5x-i3-merge), ~/bench-runs/p5x-o1b/wt-gate-P3 / wt-gate-P4, a prunable /tmp/.../wt-i3; stash "t7-interrupted" (holds a stale golden manifest copy, D-262). | `git worktree list`; `git stash list` |

## Summary for the conductor
- Gate evidence: complete, clean, canonical, single record per suite at f323902c; no P gate depends on the two known
  path failures.
- Contract: WD2 / WD3 / WD5 / WD7 / CL1-CL5 / D-265 followed; tolerances changed only as D-234, D-254, D-256, D-257
  record.
- To decide: M1 (record and fix F-G2's mesh-path portability before any desktop gate run, e.g. a PL-6-style item or a
  /home/danli link on the desktop); m1-m7 (documentation, labelling, report line, clock note, process records).
