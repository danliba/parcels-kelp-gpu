# DECISIONS

Format: ## D-NNN YYYY-MM-DD title · context · decision · consequences · approved by

## D-001 2026-11-20 Minimal Phase 0 contract by the architect
Context: Phase 0 skips the contract step, but `check.py gates P0` reads orchestra/contracts/gates.yaml and G0.5/G0.5b
need tolerances; only the architect may write orchestra/contracts/.
Decision: the architect writes a minimal "contract v0" (P0-T0): gates.yaml P0, tolerances for G0.1/G0.5/G0.5b, and a
MERGE_SPEC section for the derived KELP mesh, crop rule and time windows. Human approves before step 3.
Consequences: deviation from ORCHESTRA.md section 7 ("Step 2 is skipped"); listed for v0.4.
Approved by: human, 2026-11-20.

## D-003 2026-11-20 Mesh adapter as a tools/ script
Context: KELP cannot read the GLORYS PSY4V3R1 hgr/zgr meshes (needs one file, 3-D e3t_0/e3u_0/e3v_0, tmask or
bottom_level); the oracle environment must never see the fork.
Decision: the mesh adapter is tools/make_kelp_mesh.py (integration-engineer), run by the data-clerk, writing a derived
mesh file into ~/data/derived/. KELP reads that file through run-oracle. A fork-side adapter in src/ waits for Phase 1.
Consequences: common-mode risk R-001 (oracle and fork share the adapter), mitigated by G0.5b against Fix_W.ipynb.
Approved by: human, 2026-11-20.

## D-002 2026-11-20 Real forcing days instead of a looped day
Context: ORCHESTRA.md Phase 0 assumed one GLORYS day looped virtually. ~/data/raw now holds 31 real daily means,
2013-10-01..2013-10-31 (stamped 12:00), for U, V, W, T, S on the 437x480 box, plus the PSY4V3R1 hgr/zgr meshes.
Decision: golden runs, tests and benchmark case 1 use 10 real consecutive days, 2013-10-01..2013-10-10. Benchmark
case 2 and Phase 5 (loader, ring of time levels) use the full month 2013-10-01..10-31. A looped single day is kept
only where a test needs a frozen field on purpose.
Consequences: P0-T0, T3, T4, T5, T6, T8 briefs updated; no OceanTracker copies needed; case 2 needs no new data
request. ORCHESTRA.md section 7 text ("1 GLORYS day ... looped virtually") is now superseded by this decision (the
human edits ORCHESTRA.md). Amended 2026-11-20 (human): records are daily means at 12:00, so the 10-day window uses records 0-10,
2013-10-01 12:00 to 2013-10-11 12:00, a full 10-day run.
Approved by: human, 2026-11-20.

## D-004 2026-11-20 OceanTracker dropped from the benchmark (closes R-002)
Context: OceanTracker has no NEMO reader; its GLORYS reader takes only the regular A-grid CMEMS product, while this
project is about the native ORCA12 C-grid.
Decision: benchmark contenders are stock Parcels (1 core), KELP (all cores), fork CPU build and fork GPU build.
Benchmark case 1 keeps its setup (10 days, 5-min steps, RK4, 30 release points, 1k to 2M particles) on our native
data. OceanTracker is removed from P0-T4, G0.3 and the accuracy comparison. The oracle environment stays as it is.
Consequences: G0.3 reports Parcels and KELP only (fork builds come in at G4.6 and the final benchmark); P0-T0 brief
tells the architect to write G0.3 that way; R-002 closed. ORCHESTRA.md sections 1, 7 and the Phase 0 text still name
OceanTracker (human-only file).
Approved by: human, 2026-11-20.

## D-005 2026-11-20 Peru box crop rule (contract v0)
Context: KELP's C-grid mesh needs a positional crop whose elements have all faces and F corners (_mesh.py:105-109),
treats the raster edge as open (_mesh.py:217-222), and the forcing box (~29.95°S..4.91°N, 110°W..70°W) is fixed. The
conductor checked the raw data: the last forcing column (0-based global x = 2604, ~70.08°W) has 7 wet T cells at
about 21.2-21.6°S (Chilean coast), so a rule "last column must be land, else refuse" would refuse.
Decision: one slice for T/U/V/F, mesh and forcing; row 0 / column 0 are a frame; 12-cell margins west of 100°W and
north of 0°; south edge = first forcing row as frame (no margin; the target cannot reach 30°S exactly, first element
row ~29.88°S); east edge = last forcing column (xe = 2604). Amended before approval (human, 2026-11-20, option a):
the derived mesh makes every wet T cell of the crop's last column land at all levels (derived mbathy = 0; tmask,
bottom_level, top_level, e3t_0, e3u_0, e3v_0 follow), keeps the raw level count in the mesh variable mbathy_raw and
lists the cells in PROVENANCE.json; the forcing is not modified; the mask check reports these cells as the only
expected mismatch set (any other mismatch fails). MERGE_SPEC "Derived mesh for KELP (Phase 0)" section 3 rule 4,
sections 4-8; tolerances.yaml G0.5 mask_consistency, forcing_kelp, G0.5b.
Consequences: release points and golden runs must lie inside the element region; the crop's south edge is an open
boundary at ~29.9°S; the coast at 21.2-21.6°S is a wall at 70.08°W, a few km west of the true coast; G0.5b excludes
the landed cells from adapter-vs-Fix_W value comparisons and checks the difference as an exact set. DATA REQUEST
before the campaign: forcing extended east to ~69°W (option c); see RISKS.md R-003.
Approved by: human, 2026-11-20.

## D-006 2026-11-20 Derived KELP mesh schema and partial-step derivation (contract v0)
Context: D-003 adapter; KELP needs tmask or bottom_level/top_level, e3t_1d, 3-D e3t_0/e3u_0/e3v_0, zps-consistent
faces; Fix_W.ipynb leaves non-wet cells NaN.
Decision: NEMO mesh_mask conventions: zgr 1-D e3t_0/e3w_0/gdept_0/gdepw_0 renamed *_1d; e3t_0 3-D = e3t_1d except the
bottom wet level = e3t_ps; e3u_0/e3v_0 = min of the two neighbouring e3t_0 at every level, neighbours from the global
mesh at the crop edge; below-bottom/land values finite (e3t_1d), not NaN (conflict with Fix_W representation stated in
MERGE_SPEC section 5, row 4); attributes VertCoord=zps, ln_zps=1, IsfCav=0, Iperio=Jperio=NFold=0. All derivation uses
the derived mbathy (D-005 rule 4 applied); mbathy_raw keeps the raw values; e3t_ps/e3w_ps/hdept/hdepw are copied
unchanged (float64 in the raw file).
Consequences: G0.5b compares wet cells only; KELP's _check_zps_rule passes with zero deviation by construction.
Approved by: human, 2026-11-20.

## D-007 2026-11-20 Column-depth invariant against hdepw, not hdept
Context: the P0-T0 brief says "column depth vs hdept"; in NEMO 3.x mesh files hdept is the bottom T-point depth and
hdepw the bottom W depth (= bathymetry); ORCHESTRA.md says "vs GLORYS bathymetry".
Decision: column depth and ocean volume are checked against hdepw; hdept enters only a bracket check (inside the
bottom cell). Tolerances are not exact because cumsum(e3t_1d) differs from gdepw_1d: the conductor measured max
|cumsum(e3t_0) - gdepw_0| = 1.06 m at k = 39 (~1810 m), max relative 1.1 % at shallow levels. Values: abs 1.0 m +
rel 1e-3 (column depth, brackets), rel 1e-3 (ocean volume), as proposed (OPEN-2..4).
Consequences: tolerances.yaml P0.G0.5b column_depth_vs_hdepw, ocean_volume, hdept_hdepw_brackets.
Approved by: human, 2026-11-20.

## D-008 2026-11-20 G0.1 test piece, timing rule and the M31 window
Context: G0.1 needs "the test piece" and a time limit; D-002 says "full month" without a record range.
Decision: test piece = 32x32 T-cell sub-slice of the Peru crop centred on 12°S at the coast, records 0-2; limit 60 s
per suite, gated on the warm run, cold run reported; nested runs write to a scratch results directory. M31 = records
0-30 = 2013-10-01 12:00..10-31 12:00, at most a 30-day run (no extrapolation); W10 = records 0-10 per D-002 amended.
Consequences: benchmark case 2 runs at most 30 days, not 31; suites accept ORCHESTRA_P0_DATASET=peru|piece.
Approved by: human, 2026-11-20.

## D-009 2026-11-20 gates.yaml conventions for Phase 0
Context: check.py `gates` takes the newest results file of a suite at the commit, which may be a -k or test-piece
run; a gate that held the GPU lock would deadlock the lock test; G0.2 needs a golden layout.
Decision: P0 gates list explicit test-file prefixes (no `tests: all`); test files are named
tests/contract/<suite>/test_g<NN>[b]_<topic>.py; all P0 gates gpu: false; nested check.py runs inside tests use a
scratch ORCHESTRA_RESULTS; golden layout ~/data/golden/p0/{parcels,kelp,analytic}/ with a PROVENANCE.json each.
Mask mismatches between forcing and mesh are findings for the human, never tolerances.
Consequences: the test-engineer names files accordingly; the oracle-keeper brief must match the golden layout.
Approved by: human, 2026-11-20.

## D-010 2026-11-20 Standing rule: October 2013 is test data
Context: the October 2013 GLORYS month is a test set; the real forcing is downloaded later.
Decision: details that only affect this test set (coastline slivers, crop edges, missing cells, small mismatches with
the raw files) are decided by the conductor with the simplest safe choice, logged here as "test-data decision", and
mentioned in one line in the phase report. Anything that changes code behaviour, a tolerance or a gate still goes to
the human. Where such a choice must be written into orchestra/contracts/, the architect writes it.
Approved by: human, 2026-11-20.

## D-011 2026-11-20 East edge: option (a) permanent, no data request (test-data decision; amends D-005)
Context: D-005 made the 7 wet T cells of the crop's last column (70.08°W, ~21.2-21.6°S) land and recorded a data request
(option c, forcing east to ~69°W). The data end at ~70°W because the coast is there; the cells are a one-cell sliver
south of the study's nursery zones (6-16°S).
Decision: option (a) is permanent, not Phase 0 only. The option (c) data request is dropped; the D-005 sentence
"DATA REQUEST before the campaign ..." and MERGE_SPEC section 3 rule 4's mention of it are superseded. R-003 accepted.
Consequences: the architect removes the data-request wording from MERGE_SPEC section 3 in its next pass; no change to
any tolerance, gate or the |R| == 7 test idea.
Approved by: human, 2026-11-20 (east edge); classified as test-data decision under D-010.

## D-012 2026-11-20 Phase 0 trimmed to what Phases 1-2 need
Context: priority is the shortest path to a working Parcels+KELP CPU run (end of Phase 2).
Decision: Phase 0 runs T0 (contract v0), T1 (check.py harness), T2 (Fix_W/mesh reference; analytic golden as G0.2
requires), T3 + T5 (crop scripts, mesh adapter, derived data) and T6 (golden KELP and stock Parcels runs). Deferred
until after Phase 2: T4 benchmark harness, T8 CPU baselines (G0.3), T7 per-agent guard probes (G0.4 probe part).
G0.3 and G0.4's probe part move out of P0 to gate group P2b. All gates that remain in P0 keep their approved strictness.
Consequences: gates.yaml change (architect); R-004 (live enforcement unprobed until then).
Resolved 2026-11-20 (human): G0.3 and G0.4's probe part go to gate group P2b (after the Phase 2 gate, before Phase 3);
the analytic golden cases stay in Phase 0 as G0.2 requires.
Approved by: human, 2026-11-20.

## D-013 2026-11-20 Fix_W reference is a script, not a stored golden file (conductor, process)
Context: the contract (tolerances.yaml P0.G0.5b) re-runs Fix_W.ipynb cells 4-6 on the raw zgr slice; the approved golden
layout (D-009) has no fixw/ folder; brief P0-T2 had the oracle-keeper store a Fix_W golden file.
Decision: the oracle-keeper writes oracle/fixw_mesh.py (verbatim re-implementation, run via run-oracle); the G0.5b tests
call it. No golden file for Fix_W. This keeps the Fix_W code separate from the test-engineer and from the adapter author.
Consequences: P0-T1 and P0-T2 briefs rewritten; no gate, tolerance or golden layout change.
Approved by: conductor (no contract change; ORCHESTRA.md section 10 not triggered).

## D-014 2026-11-20 No chattr +i for Phase 0 golden; manifest is the protection (test-data decision)
Context: ORCHESTRA.md sections 9 and 10 have the human set approved golden outputs immutable (chattr +i). The Phase 0
golden outputs are built on the October 2013 test data (D-010), which will be replaced by the real forcing.
Decision: skip chattr +i for ~/data/golden/p0/ (as the conductor reads it: the KELP and stock Parcels golden on the
October 2013 data and the Phase 0 analytic cases). Protection is the golden manifest: verify_manifests.py check before
every merge and gate; any mismatch is an automatic FAIL and a human checkpoint. Golden approval in Phase 0 is delegated:
golden outputs produced as briefed, with the golden manifest frozen and verify_manifests passing, count as approved;
the conductor stops only if a golden output fails its own sanity check (the producing script's self-checks and the
conductor's independent check, e.g. analytic trajectories vs their closed form, no NaN in active particles, particle
counts conserved) or needs a tolerance or gate change.
Consequences: filesystem layer (section 9, layer 2) not used for p0 golden; R-005. Golden for the real forcing gets
chattr +i as ORCHESTRA.md says unless decided otherwise.
Approved by: human, 2026-11-20 (test-data decision under D-010).

## D-015 2026-11-20 One test-engineer brief per suite
Context: P0-T1 (harness + data + mesh suites in one brief) hit the test-engineer's maxTurns 60 without a report.
Decision: until v0.4 raises the limit, a test-engineer task that covers more than one suite is split into one brief per
suite (P{n}-T{m}a/b/... or separate task ids). The running P0-T1 session 2 (data + mesh) started before this rule; if it
stops short, the remainder is split per suite.
Consequences: more, smaller test-engineer tasks; the freeze happens once, in the last of them. ORCHESTRA.md v0.4: raise
test-engineer maxTurns for multi-suite tasks (.claude/agents/test-engineer.md, human-only).
Approved by: human, 2026-11-20.

## D-016 2026-11-20 Deepest wet level (mbathy = 49): exact identity instead of upper bounds
Context: P0-T1 found two approved G0.5b checks failing on the raw GLORYS mesh: e3t_ps <= e3t_1d[mbathy-1]*(1+1e-3)
and hdepw <= gdepw_1d[m] + s, at ~1200 Peru columns with mbathy = 49. Conductor evidence: global max mbathy = 49 (NEMO
level jpk = 50 is always land); at all 1897 mbathy = 49 crop columns e3t_ps == hdepw - gdepw_0[48] exactly (0 m), up to
2.02 x e3t_1d[48]; at mbathy < 49 the ratio is <= 1.0 and |e3t_ps - (hdepw - gdepw_0[m-1])| <= 0.082 m. NEMO stretches
the deepest wet cell to the true bathymetry. Not test-data specific (same mesh for the real forcing).
Decision: tolerances.yaml P0.G0.5b: for mbathy = 49 only, the e3t_ps upper bound and the hdepw upper bracket are
replaced by the exact identity e3t_ps == hdepw - gdepw_1d[48]; all approved bounds unchanged for mbathy < 49.
MERGE_SPEC sections 4 and 5 state the deepest-level rule. The test-engineer updates the two mesh tests and re-freezes.
Consequences: architect amendment, mesh-suite test update + re-freeze, then P0-T3.
Approved by: human, 2026-11-20.

## D-017 2026-11-20 Piece rule-4 attributes and raw forcing re-hash (test-data decision)
Context: P0-T3: the contract does not say what the G0.1 piece mesh's crop_rule4_* attributes hold; p0_provenance.py
re-hashes only hgr/zgr and copies the five forcing hashes from ~/data/raw/README.md.
Decision: keep the engineer's choice (piece copies the Peru crop_rule4_* attributes plus crop_rule4_scope = "Peru crop;
this piece contains no cell of R" and piece_* attributes). The data-clerk (P0-T5) re-hashes all raw inputs and records any
difference from README.md; a difference stops T5.
Consequences: no code, tolerance or gate change. One line in the Phase 0 report.
Approved by: conductor (test-data decision under D-010).

## D-018 2026-11-20 Time step dt = 20 min for golden runs and benchmark case 1
Context: dt = 5 min came from OceanTracker's paper setup, dropped with OceanTracker (D-004). The production step is 20 min.
Decision: the P0-T6 golden runs (KELP and stock Parcels, W10, 10k and the short 1k/1-day versions) and benchmark case 1
use dt = 20 min. Particles, release points, the 10-day window W10 and hourly output are unchanged. The contract entry
gates.yaml P2b G0.3 `case` (text "dt 5 min") is changed by the architect, dt value only. P0-T6, which had started with
5 min, is stopped and rerun with 20 min (or, if it cannot be stopped, rerun after it returns, overwriting its outputs
before the golden manifest is accepted).
Consequences: P0-T6 and P0-T4 briefs updated; no tolerance change; G2.1 later compares against the 20-min golden.
Supersedes "5-min steps" in D-004 (benchmark case 1 setup) and in ORCHESTRA.md section 7 (v0.4 list).
Approved by: human, 2026-11-20.

## D-019 2026-11-20 Stock Parcels golden reads W from file (conductor, reference setup)
Context: P0-T6 asked whether the stock Parcels golden may use W from grid_W: stock Parcels cannot compute W from
continuity; KELP computes its own W. ORCHESTRA.md section 6 lists "W: read from file (positive up)" as the Parcels side.
Decision: the stock Parcels golden uses W from the derived grid_W file (its native behaviour) with AdvectionRK4_3D; land
NaN/_FillValue -> 0 for stock Parcels. The W sign/orientation must follow stock Parcels' own NEMO handling (convert.py
nemo_to_sgrid and its 3-D NEMO tutorial data), verified by a one-particle check (positive-up W moves a particle
shallower), and recorded in PROVENANCE.json. This is a reference run of unmodified Parcels, not a fork convention: the
fork's w_source is decided in contract v1 (G1.3).
Consequences: KELP and stock Parcels golden differ in W by design; their separation is reported, never gated in Phase 0.
No code, tolerance or gate change.
Approved by: conductor (ORCHESTRA.md section 10 not triggered).
Addendum 2026-11-20 (human): with raw GLORYS W, stock Parcels particles hitting/crossing the surface and going out of
bounds are expected (the reason Fix_W exists). Report their counts at day 1 and day 10 (surface hit/cross, out of
bounds); they are not a sanity failure and W is not corrected.

## D-020 2026-11-20 Golden release set: open ocean deeper than 350 m (test-data decision; supersedes the T6 release set)
Context: the P0-T6 release set (30 points, mostly 6-16°S nursery zones) is replaced by the human.
Decision: release the 10k particles anywhere in the box's open ocean where the seafloor is deeper than 350 m; nursery
zones ignored. 90% (9000) at 300 m depth (main set); 10% (1000) as an edge-case set: 500 at 10 m depth and 500 at 10 m
above the seafloor; the edge-case set is reported separately and is report-only. dt = 20 min, W10 (10 real days),
hourly output unchanged. Conductor's reading, simplest safe choice: "the box" = the element region of the Peru crop
inside the target box (MERGE_SPEC section 3: no frame row/column, no 12-cell west/north margins, no R cell);
"seafloor" = the derived column depth D = sum of e3t_0 over wet levels (mesh used by KELP; hdepw differs by <= ~1 m);
positions drawn uniformly over the eligible wet T cells (one cell per particle with replacement, uniform position
within the cell), seed 20131001; the short 1k/1-day version uses the same rules (900 / 50 / 50).
Consequences: P0-T6 restarted with this release set; G2.1 will later use the main set (the edge-case set's role in
G2.1 tolerances is for contract v1, architect + human). No code, tolerance or gate change.
Approved by: human, 2026-11-20 (test-data decision under D-010; conductor's reading stated above).

## D-021 2026-11-20 Release set: 2° from every edge; output every 4 h (test-data decision; amends D-020)
Context: the human refined D-020 before P0-T6 run 3.
Decision: as D-020 (open ocean, seafloor deeper than 350 m, nursery zones ignored; 9000 at 300 m; edge-case set 500 at
10 m + 500 at 10 m above the seafloor, reported separately, report-only; dt = 20 min; W10 real days), plus: every release
position at least 2° (taken as 24 grid cells) from every edge of the forcing box; output every 4 hours (was hourly).
Conductor's reading, simplest safe choice: the edge distance is measured in grid cells from every edge of the derived
Peru forcing crop the models actually read (rows ys..ye, columns xs..xe of MERGE_SPEC section 3, incl. the open north/
west/south edges and the east edge at 70.08°W): eligible T cells need j - ys >= 24, ye - j >= 24, i - xs >= 24,
xe - i >= 24 (crop-local 24 <= jc <= ny-25, 24 <= ic <= nx-25). On the south and east edges this is the same as measuring
from the raw forcing box; on the north and west edges it is stricter (the raw box extends further). Also kept from
D-020: inside the target box, not in R, wet, D > 350 m. Output: KELP output_freq 12 (4 h / 20 min), Parcels outputdt
14400 s; the time axis of every golden output is 0, 4, ..., 240 h.
Consequences: P0-T6 run 3 uses this set; the conductor's sanity counts (D-019 addendum) are taken at day 1 and day 10
outputs (24 h, 240 h). No code, tolerance or gate change.
Approved by: human, 2026-11-20 (test-data decision under D-010; conductor's reading stated above).

## D-022 2026-11-20 Stock Parcels golden: delete particles on error and log them (conductor, reference setup)
Context: P0-T6 run 2: unmodified stock Parcels 4.0.4.dev7 aborted the 10k run with GridSearchingError at 7.3 h for a
particle exactly on a grid edge (x = -79.708336); with a delete-on-error recovery kernel (stock Parcels pattern) 117 of
10000 particles were deleted by day 10. KELP kept all 10000.
Decision: the stock Parcels golden keeps the delete-on-error kernel. Every deletion is logged per particle (trajectory id,
time, Parcels StatusCode / error type, last position) in a file next to the trajectories, so that surface crossings and
out-of-bounds (D-019 addendum: expected with raw W, report-only) are separated from grid-search errors. KELP vs Parcels
comparisons use the particles present in both at the compared time; the deleted counts are reported per type.
The golden is not "fixed" by nudging particles or changing W.
Consequences: R-007 (stock Parcels grid search fails exactly on a grid edge; the fork must not inherit this; Phase 2
status-code work, G2.2). No code, tolerance or gate change.
Approved by: conductor (reference-run choice; ORCHESTRA.md section 10 not triggered).

## D-023 2026-11-20 Phase 0 audit split into two sequential parts (conductor, process)
Context: the P0 gate-auditor (brief P0-A) hit its maxTurns 40 without writing a report (216,907 tokens, 44 tool uses,
304 s); nothing written, no side effects. The guard lets the gate-auditor write only orchestra/reports/P{n}-AUDIT.md.
Decision: the audit runs as two sequential gate-auditor sessions on the same checklist split in halves: P0-A1 (contract
compliance on the data, test validity, independence) writes P0-AUDIT.md part 1; P0-A2 (manifests and edit history,
check.py evidence, golden provenance, later-phase risks, process deviations) reads part 1, adds part 2 and the overall
verdict. Each writes its report skeleton first and updates it after every checklist item. The checklist is unchanged;
no conclusions are handed to the auditors (only file and commit lists).
Consequences: ORCHESTRA.md v0.4: gate-auditor maxTurns 40 too low for a full phase audit; per-part audits or a higher
limit (.claude/agents/gate-auditor.md, human-only).
Approved by: conductor (process; ORCHESTRA.md section 10 not triggered).
Addendum 2026-11-20: the human raised maxTurns to 120 for gate-auditor and test-engineer (34d68a06), so the v0.4 item is
done. P0-A1 keeps its 40-turn limit (already running); P0-A2 runs at 120.

## D-024 2026-11-20 D-015 lifted (human)
Context: D-015 limited test-engineer briefs to one suite until maxTurns was raised; the human raised it to 120 (34d68a06).
Decision: D-015 is lifted. Test-engineer briefs may cover several suites again; split a brief only if a task is unusually
large.
Consequences: none for Phase 0 (only VERIFY remains, already multi-suite). No code, tolerance or gate change.
Approved by: human, 2026-11-20.

## D-025 2026-11-21 Phase 0 gate approved; Phase 1 starts with the check.py evidence fix (human)
Context: PHASE-P0.md, all 7 P0 gates PASS at 8858c86e; audit PASS-WITH-ISSUES with 2 major issues in tests/check.py
(I4-1 partial evidence via -k/--deselect; I4-2 data overrides not recorded).
Decision: Phase 0 gate approved (PASS-WITH-ISSUES); tag gate-P0 at 60829d4c. The first Phase 1 task is the check.py fix:
reject -k/--deselect runs and data overrides as gate evidence, check each gate's expected test list, re-freeze. The human
handles the worktree base (P-2) and the clean-up (P0-T3 worktree, bootstrap zip) and moves the repo to ~/parcels-gpu.
Consequences: gate mechanics change in Phase 1 (approved here); tests manifest re-freeze by the test-engineer.
Approved by: human, 2026-11-21.

## D-026 2026-11-21 Contract v1 drafted in two architect sessions (conductor, process)
Context: P1-T1 (one brief for all of contract v1) hit the architect's maxTurns 40 after 63 reads, nothing written
(201,305 tokens, 333 s). No side effects (git status clean).
Decision: contract v1 is drafted in two sequential architect sessions with narrowed reading lists and a skeleton-first
rule: P1-T1a = what Phase 1 needs (rows horizontal grid, velocity location, vertical, units, W, partial cells; land
decoding I1-1; I1-3 text fix; plan item 5; tolerances and gates P1 G1.1-G1.5; Phase 1 interface stubs; Phase 1 fixture
list); P1-T1b = the other section 6 rows (status codes incl. R-007, storage, identity, RNG, time incl. I6-1, package
identity, memory budget, GPU math mode options) and plan items 3, 4, 6 (G2.1 metrics incl. edge sets). T1b reads T1a's
output. Both are drafts for one human approval at checkpoint 1. Contract scope unchanged.
Consequences: ORCHESTRA.md v0.4: architect maxTurns 40 is low for a full contract pass (.claude/agents/architect.md,
human-only).
Approved by: conductor (process; ORCHESTRA.md section 10 not triggered).
