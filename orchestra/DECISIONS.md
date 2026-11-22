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

## D-027 2026-11-21 Surface-fix test: one day in Phase 1, one month before Phase 5 (architect, P1-T1a; plan item 5)
Context: ORCHESTRA.md section 6 plan inconsistency 5: the plan reproduces one month of W_YYYY-MMfc.nc, Phase 1 has one
day. The arithmetic per record is identical, so a one-day check finds every formula error; the month adds only
coverage of the other 30 records, which nothing uses before Phase 5.
Decision (proposed): G1.4 checks record 0 (2013-10-01) against a one-day Fix_W golden (tolerances P1.G1.4
fixw_reproduction_day: max over wet W points of |a - b| <= 2**-23 * max(|b|, |W_merc|), 0 differing points expected).
The month is a new P gate G1.4b in a new gate group P4b (judged after the Phase 4 gate, before Phase 5 tests are
frozen), suite wfield, test file test_g14b_fixw_month.py, same tolerance per record (tolerances P4b.G1.4b); its golden
~/data/golden/p1/fixw/W_2013-10fc_peru.nc is produced by the oracle-keeper after the Phase 4 gate. (OPEN-11.)
Consequences: gates.yaml new key P4b; check.py `gates P4b` must work like `gates P2b`; one oracle-keeper task and one
test-engineer task are scheduled after the Phase 4 gate.
Approved by: human, 2026-11-21 (D-042).

## D-028 2026-11-21 W at the seam: sign, options, parity default; continuity W gated exactly (architect, P1-T1a)
Context: KELP computes W from continuity, positive down, on K+1 interfaces, w = 0 at the floor, surface value = the
residual; GLORYS file W is positive up; stock Parcels negates it (convert.py:321); Fix_W.ipynb subtracts a linear
profile from the file W. ORCHESTRA G1.3: the human chooses w_source after the report.
Decision (proposed): MERGE_SPEC v1.5. Seam W is m/s positive down on K+1 interfaces, 0 at and below the floor.
w_source in {continuity, file} (file = decoded vovecrtz negated, as stock Parcels); w_surface in {residual, fixw}
(fixw = w - ((H - d)/H) w(0), identical to Fix_W cells 13-14 after negating W and z); all four combinations stay in
the contract (OPEN-3). Tests and every oracle comparison use continuity + residual (the KELP combination). The
production default is not set here: the human picks it after G1.3. The Fix_W reproduction uses the notebook's depthw
and H_bottom on the raw mesh and is compared at wet W points only, floor values reported (OPEN-4), on W decoded from
the fill value first (OPEN-5). Continuity W is gated bit-exact against the KELP fixture in G1.4 (OPEN-2).
Consequences: interfaces src/parcels/gpu/interfaces.py (WSource, WSurface, w_from_continuity, surface_fix,
fixw_h_bottom, fixw_reproduce, w_at_seam); G1.4 tests test_g14_continuity_w.py, test_g14_surface_floor.py,
test_g14_linear.py, test_g14_fixw_day.py.
Approved by: human, 2026-11-21 (D-042).

## D-029 2026-11-21 Horizontal index mapping and velocity location; regional layout only (architect, P1-T1a)
Context: Parcels' nemo_to_sgrid uses F points as nodes with LOW face padding; KELP makes element (j, i) of T(j, i)
with F corners SW = F(j-1, i-1) .. NE = F(j, i), u on the east and v on the north face. The Peru crop is regional.
Decision (proposed): MERGE_SPEC v1.1 and v1.2. SGRID node (y, x) = F(j, i) with (y, x) = (j, i); Parcels node-cell
(yi, xi) = KELP element (yi + 1, xi + 1); U[y_center = j, x = i] = u[j, i], V[y = j, x_center = i] = v[j, i], no index
shift; the frame row/column is the SGRID LOW padding face; open raster edges S, N, W, the east edge closed by rule 4.
The conversion supports the regional layout only (pad_cols = pad_row = False, c0 = 0, ni = 0) and refuses periodic or
folded layouts (OPEN-1). Stock Parcels' CGrid_Velocity offsets are pinned by a test, not assumed.
Consequences: interfaces src/parcels/kelp/interfaces.py; G1.1 tests test_g11_index_mapping.py, test_g11_layout.py.
Approved by: human, 2026-11-21 (D-042).

## D-030 2026-11-21 G1.2 is already gated by G0.5 / G0.5b (architect, P1-T1a)
Context: ORCHESTRA G1.2 "mesh adapter passes KELP's zps checks (if not already gated in G0)". The adapter moved to
Phase 0 (tools/make_kelp_mesh.py, D-003); G0.5 mesh_kelp_load runs KELP's checks, G0.5b schema checks the min rule.
Decision (proposed): G1.2 is a P gate that re-runs tests/contract/data/test_g05_mesh_kelp.py (suite data) at the
Phase 1 commit with the P0 tolerances unchanged; no new test file (OPEN-6).
Consequences: gates.yaml P1.G1.2; the data suite must be run at the Phase 1 gate commit.
Approved by: human, 2026-11-21 (D-042).

## D-031 2026-11-21 Partial cells from the derived mesh; land decoding (I1-1); I1-3 count fix (architect, P1-T1a)
Context: D-003 put the GLORYS mesh adapter in tools/ (data-clerk); audit I1-1: T, S and W mark land with the float32
fill 9.96921e36, U and V with NaN; audit I1-3: the m = 49 column count is 1882, not 1897.
Decision (proposed): MERGE_SPEC v1.6 and v1.7. The fork has no mesh adapter in src/: its conversion reads the derived
mesh file and reproduces KELP's compact partial levels (common mode R-001 accepted; G0.5b remains the independent
check). Fluxes (u e2u) e3u, (v e1v) e3v and volumes area e3t in float64 in that order. Land: U/V NaN -> 0 and face-level
masking; T/S/W fill (attribute or default) and NaN -> land, decoded without relying on xarray masking; any other
non-finite or > 1e30 value, or land at a derived wet point, is refused. I1-3: "1897" -> 1882 at MERGE_SPEC section 4
and tolerances.yaml G0.5b (two reasons), text only.
Consequences: G1.1 tests test_g11_face_fluxes.py, test_g11_cell_volumes.py, test_g11_land_decoding.py.
Approved by: human, 2026-11-21 (D-042).

## D-032 2026-11-21 Vertical coordinate ownership and units at the kernel boundary (architect, P1-T1a)
Context: KELP's 3-D step runs in s = k + zeta, converting z -> s at step start and s -> z at step end; Parcels' depth is
metres positive down; Parcels' spherical interpolators return degrees/s, KELP converts m/s in the integrator.
Decision (proposed): MERGE_SPEC v1.3 and v1.4. The kernel owns s and keeps it local to a step; particle state and every
other interface carry z in metres positive down (OPEN-8). Interfaces are zw = r_[0, cumsum(e3t_1d)], not depthw.
Only SI quantities cross the conversion -> kernel boundary; the KELP-path kernel uses KELP's geometry constants
(copied, recorded in the fixture); user kernels keep Parcels' degrees/s (OPEN-7).
Consequences: part B (storage) must store z, not s, unless OPEN-8 is answered (b).
Approved by: human, 2026-11-21 (D-042).

## D-033 2026-11-21 Status codes: one mapping table, KELP pair stored, Parcels state derived (architect, P1-T1b)
Context: ORCHESTRA row 7; Parcels StatusCode is a transient kernel-loop state, KELP keeps ParticleStatus + sticky
FailureReason per particle; R-007 (stock Parcels GridSearchingError on an exact grid edge); part A H5 (dry ring), H6
(open edges).
Decision (proposed): MERGE_SPEC v1.12 S1-S13. The KELP path stores (kelp_status, failure_reason) and derives Parcels'
state: (ALIVE, NONE) -> Success, (OUTSIDE, INTERPOLATION_FAILED) -> 51, (OUTSIDE, OUT_OF_BOUNDS) -> 60; codes 52 and 61
never occur on the KELP path; SURFACE_HIT / BOTTOM_HIT stay reserved; the dry ring is in-domain with zero velocity; exits
through the open S/N/W edges are S2/S3. After OUTSIDE the particle is kept frozen in its slot (OPEN-12 (a)).
Consequences: G2.2 tolerance P2.G2.2 status_mapping; oracle-keeper builds the edge-case fixture in Phase 2.
Approved by: human, 2026-11-21 (D-042).

## D-034 2026-11-21 Particle storage: device SoA, slot states, float64 positions (architect, P1-T1b)
Context: ORCHESTRA row 8; D-032 (state carries z in m); Parcels' default Particle is float32 in x, y, z.
Decision (proposed): MERGE_SPEC v1.13: one array per field (particle_id i8, lon/lat/z f8, t_release f8, codes i8,
slot_state u1 FREE/PENDING/ACTIVE/RETIRED, elem hint i4, state i4, user variables); data never moves between slots;
RETIRED -> FREE only after the final output write. The KELP path keeps float64 positions whatever the user's particle
class (OPEN-13 (a)).
Consequences: G3.1, G4.4 sizing (v1.19); G2.3 unaffected by the dtype.
Approved by: human, 2026-11-21 (D-042).

## D-035 2026-11-21 Particle identity and RNG keyed on particle_id (architect, P1-T1b)
Context: ORCHESTRA rows 9, 10: stable id independent of slot; KELP's SplitMix64 scheme unchanged.
Decision (proposed): MERGE_SPEC v1.14, v1.15. particle_id (int64, cf_role trajectory_id) assigned 0, 1, ... in creation
order, never reused; fork id k = KELP index k for every oracle comparison. RNG key (seed, realization_id = 0,
particle_id, step_i, component_id) in uint64, KELP's chain, uniforms and Box-Muller unchanged. KELP's 3-D C-grid step
has no diffusion, so G2.1/G4.1 trajectories draw no random numbers.
Consequences: G4.2 per-id rerun and RNG checks (tolerances P4.G4.2).
Approved by: human, 2026-11-21 (D-042).

## D-036 2026-11-21 Time: the fork's run loop owns the clock; G2.1 matches by time (architect, P1-T1b)
Context: ORCHESTRA row 11; audit I6-1: the KELP golden has no t = 0 record (60 records 4..240 h vs stock Parcels' 61).
Decision (proposed): MERGE_SPEC v1.16. t float64 s from record 0; bracket and stage weights as KELP's
_resolve_time_bracket / _make_stage_vels; on the KELP path dt and release times are integer seconds on step boundaries
(OPEN-20), so every clock value is exact; step_i keys RNG and release; comparisons with KELP output match by time value.
Consequences: time-bracket fixture (oracle-keeper, Phase 2); G3.3 checkpoints step_i.
Approved by: human, 2026-11-21 (D-042).

## D-037 2026-11-21 GPU math mode and the G4.1 metric (plan item 1) (architect, P1-T1b)
Context: ORCHESTRA row 12, to be fixed before Phase 4 tests are frozen; KELP CPU has fastmath off everywhere;
numba-cuda contracts multiply-adds into FMA by default; plan item 1: about 1 m after 10 days (resolved in the plan).
Decision (proposed): MERGE_SPEC v1.17, option (A) of OPEN-14: fastmath off; FMA contraction off on the GPU, proved by a
probe kernel and a PTX scan (no fma/mad); IEEE division and sqrt; libdevice transcendentals (cos in every stage; log,
sqrt, cos, sin in the RNG normals). Consequences for gates: W field (w_from_continuity, surface_fix) and RNG hash and
uniforms bit-identical CPU vs GPU; G4.1 trajectories by tolerance (per step 1e-6 m; day 10 main set horizontal median
0.1 / p95 1.0 / max 10 m, vertical 0.01 / 0.1 / 1 m); G4.2 GPU reruns bit-identical per particle id.
Alternatives: (B) fork-owned cos/log/sin for bit-identical G4.1 at the cost of exact G2.1 per-step; (C) fastmath.
Consequences: tolerances P4.G4.1, P4.G4.2 (written for (A)); if undecided at checkpoint 1, it stays a blocker for the
Phase 4 test freeze.
Approved by: human, 2026-11-21 (D-042).

## D-038 2026-11-21 G2.1 "to float rounding" as numbers (architect, P1-T1b; plan item 6)
Context: ORCHESTRA section 6 item 6; D-020/D-021 sets (main 9000 at 300 m; edge_surface, edge_bottom report-only);
context numbers KELP vs stock Parcels at day 10 (main 52 m / 0.54 km median / p95).
Decision (proposed): tolerances P2.G2.1: per step max 1e-6 m (h and v) and codes exact on all three sets; trajectory
main set at day 1 and day 10: horizontal median 0.01 / p95 0.1 / max 1.0 m, vertical 0.001 / 0.01 / 0.1 m, codes exact;
edge sets: codes gated, day-10 metrics reported (OPEN-15 (a), amends D-020/D-021 for per-step and codes only). Requires
float64 KELP golden positions (OPEN-16 (a)). Tests use W10 real days (D-002 amended), not "looped" days.
Consequences: oracle-keeper per-step fixture in Phase 2; gates.yaml P2 written in the Phase 2 contract step.
Approved by: human, 2026-11-21 (D-042).

## D-039 2026-11-21 Phase 5 done-criterion (architect, P1-T1b; plan item 3)
Context: the plan's done-criterion is one 223-day season without the GPU waiting on disk; ORCHESTRA gates a 30-day run
(G5.4) and makes the season R gate G5.5 deferrable to Phase 8 by a recorded decision; ~24 GB of real data needed.
Decision (proposed, OPEN-17 (a)): Phase 5 gate = G5.1-G5.4 plus G5.2; G5.5 deferred to Phase 8; a G5.5-proxy R report
in Phase 5 runs 223 days on M31 cycled with records reloaded from disk. Option (b): keep G5.5 in Phase 5 if the human
supplies the season's data before Phase 5 tests are frozen.
Consequences: Phase 5 contract step writes the proxy entry; no gate changed now.
Approved by: human, 2026-11-21 (D-042).

## D-040 2026-11-21 Ichthyop reference runs deferred to Phase 6 (architect, P1-T1b; plan item 4)
Context: the plan puts Ichthyop reference runs in Phase 0; ORCHESTRA defers them to Phase 6 (JDK and configs, biology).
Decision (proposed): confirmed deferral to Phase 6; no gate before Phase 6 references Ichthyop; G0.2 holds no Ichthyop
golden (consistent); Ichthyop source code stays out of scope.
Consequences: none before Phase 6.
Approved by: human, 2026-11-21 (D-042).

## D-041 2026-11-21 Package identity and memory budget (architect, P1-T1b)
Context: ORCHESTRA rows 13, 14; G0.7 import isolation; plan item 2 (2.0 M peak, 20,000 per day).
Decision (proposed): MERGE_SPEC v1.18: fork only from src/, stock Parcels and KELP only in the oracle env, no fork
module imports kelp, fork output carries its commit. MERGE_SPEC v1.19 (OPEN-19): capacity 2.5 M slots (25 % margin),
<= 140 B per slot (<= 350 MB), ring depth 4 (min 3) at about 88 MB per record for the Peru crop, statics <= 500 MB,
peak VRAM <= 4.5 GB on the 6 GB card; auto-sizing reports its choice.
Consequences: G4.4 budget; G5.1 ring depth.
Approved by: human, 2026-11-21 (D-042).

## D-042 2026-11-21 Contract v1 approved (human, checkpoint 1)
Context: contract v1 draft (P1-T1a, P1-T1b): OPEN-1..OPEN-20, D-027..D-041.
Decision: approved with these answers. OPEN-4: reproduce Fix_W as written, compare at wet points only, report floor
values without gating; the intended behaviour, and the fork's, is W = 0 at the true floor including partial cells.
OPEN-14: option (A) (fastmath off, FMA contraction off proven by probe kernel + PTX scan, standard libdevice); revisit
only in tuning. OPEN-10: salinity proxy (test data). OPEN-3, 15, 17, 19 and all other OPEN items as recommended
(OPEN-16 resolved: KELP golden lon/lat/z are float64). D-027..D-041 approved.
Consequences: architect revision P1-T1c removes the draft marks, writes the answers into the contract (incl. the fork's
floor W = 0 requirement under OPEN-4) and sets D-027..D-041 to approved. Then step 3.
Approved by: human, 2026-11-21.

## D-043 2026-11-21 Phase 1 fixtures approved by the conductor's sanity check (extends D-014; test-data decision)
Context: ORCHESTRA.md section 10 item 2 (golden approval). D-014 delegated golden approval for ~/data/golden/p0 (October
2013 test data). The Phase 1 fixtures (~/data/golden/p1) are built on the same test data; the human asked the conductor
on 2026-11-21 to proceed through fixtures, tests, freeze, commit and BUILD unattended.
Decision: D-014 applies to ~/data/golden/p1: no chattr +i; fixtures produced as briefed, golden manifest frozen,
verify_manifests passing and the producing script's self-checks plus the conductor's independent check passing count as
approved. The conductor stops if a fixture fails its sanity check or needs a tolerance or gate change.
Consequences: R-005 covers p1 too.
Approved by: conductor under the human's instruction of 2026-11-21 (test-data decision under D-010); listed for the human.

## D-044 2026-11-21 surface_fix refuses a column depth that is not the true floor (conductor, from P1-T1c)
Context: D-042 (OPEN-4): the fork's W is 0 at the true floor including partial cells. P1-T1c wrote this into MERGE_SPEC
v1.5 W1/W5/W6 and added a precondition to src/parcels/gpu/interfaces.py surface_fix / w_at_seam(FIXW).
Decision: keep it: surface_fix raises ValueError at a wet column if d[nlev] != H or d[0] != 0. It implements the approved
floor rule (no tolerance, gate or signature change); listed for the human in the next checkpoint summary.
Approved by: conductor (implements D-042; ORCHESTRA.md section 10 not triggered).

## D-045 2026-11-21 Fix_W reproduction uses the notebook's own z = -depthw_ps (conductor, implements D-042)
Context: P1-T2 found that Fix_W.ipynb cell 13 uses z = -depthw_ps (per-column interface depth, cells 4-5 and 7, partial
cell included), not the W file's 1-D depthw assumed in MERGE_SPEC v1.5 W6 and the fixw_reproduce stub. With it,
depthw_ps[mbathy] == H_bottom bitwise, so Fix_W's floor value is exactly 0 (the OPEN-4 concern does not arise);
W_fixed/W_eta are NaN below the floor and on land, as written. Conductor sanity check of the p1 fixtures (D-043): KELP
continuity W recomputed from the fixture fluxes equals w_cont bit for bit; w_cont == 0 at k >= nlev; fixw finite at wet
points, W_fixed[0] == 0 at wet columns, W_fixed == W_merc - W_eta exactly at wet points.
Decision: architect amendment P1-T1d: W6, the floor paragraph, v1.9 notes, tolerance reason text and the fixw_reproduce
signature follow the notebook as written (D-042). No tolerance number, gate, suite or prefix changes.
Approved by: conductor (implements the human's D-042 "reproduce Fix_W as written"); listed for the human.

## D-046 2026-11-21 Implementation modules; north-edge V NaN decodes to 0 as KELP (conductor, contract consistency)
Context: P1-T3 (tests frozen, 110/110 fail on stubs). (1) The contract named no implementation module; the tests call
functions on parcels.{kelp,gpu}.interfaces, which engineers may not edit. Human, 2026-11-21: the architect records the
module names as a small amendment, no stop if nothing else changes. (2) MERGE_SPEC v1.7 L3 (raise on a land marker at a
derived wet point) contradicts v1.1 H6 + G1.1 face_fluxes (exact vs KELP) at 42 north-edge faces V[k, ny-1, i] where the
raw V is NaN at k < face level (GLORYS masks by the outer neighbour outside the crop); KELP decodes them to 0.0.
Decision: P1-T1e architect amendment: (1) one implementation module per side, bound into interfaces.py by an explicit
name list; (2) at open-edge faces whose outer neighbour lies outside the crop, NaN at k < face level decodes to 0.0 as
KELP and is counted, not raised (the only reading under which the approved G1.1 can pass; frozen tests already require
that the real record does not raise); (3)-(5) docstring and text clarifications (continuity W sum-then-divide; KELP's
land values of e3b/e3u/e3v; T/W wet-point refusal exercised from Phase 2). No tolerance number, gate or test changes.
Approved by: conductor (item 1 pre-approved by the human; item 2 resolves an inconsistency in favour of the approved
gate); listed for the human at the next checkpoint.

## D-047 2026-11-22 Phase 1 gate proposed PASS-WITH-ISSUES; G1.3/G1.5 JSON placed per contract (conductor)
Context: check.py gates P1 at clean 6d0324d8: G1.1, G1.2, G1.4 PASS (~/.orchestra-results/gates-P1-6d0324d8c8.json);
G1.3, G1.5 report gates; audit P1-AUDIT.md PASS-WITH-ISSUES (0 blocker, 2 major I2-1 / I3-1, 12 minor).
Decision: propose PASS-WITH-ISSUES to the human (PHASE-P1.md). Report gates: G1.5 "yes" accepted as computed; G1.3
proposal continuity + residual as production default (human decides, OPEN-3). Audit I7-1: the two report JSON files
copied unchanged from ~/data/derived/p1/reports to orchestra/reports (sha256 equal to the P1-T7 record); PNGs stay in
~/data/derived. No tag until the human approves.
Approved by: human, 2026-11-22 (D-048).

## D-048 2026-11-22 Phase 1 gate approved; production W default; ratifications; first Phase 2 task (human, checkpoint 3)
Decision (human): (1) Phase 1 gate PASS-WITH-ISSUES approved; tag gate-P1 at the report commit af559d92.
(2) Production W default (OPEN-3, MERGE_SPEC v1.5 W8): w_source = continuity, w_surface = fixw (W = 0 at the surface,
as in the human's Fix_W practice). Tests and every KELP comparison keep continuity + residual. (3) G1.5: the Peru box
is a regular Mercator mesh; any analytic-index cell search keeps a general-search fallback. (4) D-043, D-044, D-045 and
D-046 item 2 ratified. From Phase 2 on, the conductor stops for every contract change, however small (closes audit
I3-1, I8-1). (5) First Phase 2 task approved: contract row + test for w_at_seam(FIXW) == surface_fix at every point
(I2-1), refuse packed int16 forcing (I6-1), refuse or widen float32 W input (I6-2), north-edge NaN exception for V
only (I2-2). (6) The human handles the guard review (I8-3) and the stale worktrees.
Consequences: the architect writes (2), (3) and (5) into the contract in the Phase 2 contract step; that draft goes to
the human at checkpoint 1 before tests are written. With (2), fixw is used in production on continuity W, so I2-1
(the seam function's FIXW path) is now on the production path.
Approved by: human, 2026-11-22.

## D-049 2026-11-22 Phase 2 contract step in two architect sessions (conductor, process)
Context: the Phase 2 contract step has two parts: the D-048 amendments (W default, G1.5 rule, I2-1, I6-1, I6-2, I2-2,
text) and the Phase 2 rows MERGE_SPEC v1.21 leaves open (gates.yaml P2 incl. G2.3, fixture formats, kernel / SoA /
status / bracket stubs, kernel name). P1-T1 hit maxTurns on a step of this size (D-026).
Decision: P2-T1a (amendments) then P2-T1b (Phase 2 rows), sequential, same files; one human approval for both
(checkpoint 1). Per D-048 nothing is committed or tested before that approval.
Approved by: conductor (process only; no contract content).

## D-050 2026-11-22 Contract v1 amendments from D-048 and the Phase 1 audit (architect, P2-T1a)
Context: D-048 items 2, 3, 5; P1-AUDIT I2-1, I2-2, I6-1, I6-2, I1-1, I8-2. Phase 1 gate closed.
Decision (proposed): (1) MERGE_SPEC v1.5 W8: production default w_source = continuity, w_surface = fixw; a keyless run
config gets the default per key; every KELP/oracle comparison sets continuity + residual explicitly. (2) v1.1 H8: an
analytic-index cell search only behind the general search (G1.5 metrics computed at load; hint or checked candidate;
bit-identical result). (3) v1.5 W11: w_at_seam == surface_fix (FIXW) / its input (RESIDUAL) bitwise everywhere, both
sources. (4) v1.7 L5: packed or non-float forcing refused (ValueError) in decode_land (dtype), face_velocities and
face_velocities_from_sgrid (dtype, scale_factor, add_offset in attrs and encoding), and from Phase 2 in the T/S/W
reader. (5) v1.5 W9: non-float64 derived inputs to the seam-W functions refused (OPEN-21 (a)). (6) v1.7 L3: north-edge
NaN exception for V[:, ny-1, :] only. (7) Text fixes I1-1, I8-2. New tolerances key and gates group P2a (G1.1a
conversion, G1.4a wfield; OPEN-22 (a)); tests test_g11a_packed_refusal.py, test_g11a_north_edge_v_only.py,
test_g14a_seam_fixw.py, test_g14a_dtypes.py. No P0/P1 number, gate or test path changed; no signature changed.
Report: orchestra/reports/P2-T1a-architect.md.
Approved by: human, 2026-11-22 (D-052).

## D-051 2026-11-22 Contract v1 Phase 2 rows (architect, P2-T1b)
Context: D-049 part B; MERGE_SPEC v1.21 "left for the Phase 2 contract step"; ORCHESTRA G2.1-G2.3.
Decision (proposed): (1) KELP kernel parcels.kernels.AdvectionRK4_3D_KELP; ParticleSet.execute routes to the KELP path
when it is first in the kernel list (v1.24, OPEN-23 (a)). (2) Run config: TOML file named by PARCELS_KELP_CONFIG, W8
defaults per key, parity runs set continuity + residual explicitly (v1.25, OPEN-24 (a)). (3) Forcing per record from
Phase 1 functions only; T/S/W reader read_tsw with the v1.7 L3/L5 refusals (v1.26). (4) Stubs in new packages
parcels.kelp.run (integration) and parcels.gpu.step (numerics), bound as D-046 (v1.27). (5) Three oracle fixtures under
~/data/golden/p2 (step, edge cases, bracket), script sha256 in PROVENANCE (v1.28). (6) G2.3: token diff of
oracle/golden_parcels.py vs tests/contract/kelpstep/scripts/golden_parcels_kelp.py, exactly one changed NAME token, plus
a 1-day run (v1.29, OPEN-25 (a)). (7) User writes: change-detection rule (v1.30, OPEN-28 (a)). (8) Tracer sampling
deferred to Phase 6 (OPEN-26 (a)); R-006 stays Phase 3. (9) CPU step per v1.17, KELP's own cos implementation per call
site (K10). (10) Gates group P2 (suite kelpstep), new tolerance entries; P2a G1.1a gains test_g11a_tsw_refusal;
OPEN-22 (a) in the draft; OPEN-27 raised. No P0/P1 number, gate or test path changed; no existing P2/P4 number changed.
Report: orchestra/reports/P2-T1b-architect.md.
Approved by: human, 2026-11-22, with two additions (D-052).

## D-052 2026-11-22 Phase 2 contract approved with two additions (human, checkpoint 1)
Decision (human): D-050 and D-051 approved with the recommended answers to OPEN-21..OPEN-28 (OPEN-21 (a) refuse;
OPEN-22 (a) group P2a; OPEN-23 (a) AdvectionRK4_3D_KELP; OPEN-24 (a) TOML via PARCELS_KELP_CONFIG; OPEN-25 (a)
oracle/golden_parcels.py; OPEN-26 (a) tracers to Phase 6; OPEN-27 (a) S10 release_step 2; OPEN-28 (a) change detection),
plus: (1) OPEN-24: if PARCELS_KELP_CONFIG is unset, documented defaults apply (production W = continuity + fixw), so an
unmodified Parcels script runs without any config file. (2) OPEN-26: the deferral holds on condition that the step and
kernel interfaces, and the Phase 4 GPU kernel design, leave room for sampling T at the particle without redesign;
recorded as a contract note.
Consequences: P2-T1c architect folds in the answers and the two additions (draft marks removed). Then step 3 unattended
(human, 2026-11-22: fixtures, tests, stub failures, freeze, BUILD until the next checkpoint). p2 fixture approval: the
human's instruction covers step 3 unattended, so D-043's conductor sanity check applies to ~/data/golden/p2 (test data,
D-010); listed for the human at the next checkpoint. Any further contract change stops the pipeline (D-048).
Approved by: human, 2026-11-22.

## D-053 2026-11-22 OPEN-29, empty config, R-007 point, idx_vel (human)
Decision (human): (1) OPEN-29: with PARCELS_KELP_CONFIG unset the mesh is inferred from the fieldset's source file,
accepted only if the bitwise node check (glamf/gphif == fieldset nodes) passes; otherwise PARCELS_KELP_MESH; otherwise
ValueError naming both. (2) PARCELS_KELP_CONFIG set to "" -> ValueError (P2-T1c case iii) confirmed. (3) R-007 grid-edge
point in F-S probes and F-E S9: x = glamf[:, 256] of the Peru crop mesh (-79.70833587646484, exact node column), latitude
by a stated rule, depth 300 m (the P0-T6 latitude/depth were never recorded). (4) idx_vel = idx_a (KELP file_idx) for an
interpolated bracket; idx_vel_next = idx_b forward, idx_a backward, as KELP.
Consequences: architect amendment P2-T1d, then P2-T2 rerun, P2-T3, freeze, commit, BUILD unattended.
Approved by: human, 2026-11-22.

## D-054 2026-11-22 Standing rule: pure clarifications without a stop (human)
Decision (human): a contract gap that is a pure clarification — no change to any number, tolerance, gate or expected
test outcome, and following KELP or an existing contract convention — may be resolved by the architect with the
conductor's approval, without stopping. Each is logged here as "clarification (D-054)" and listed in the next
checkpoint summary for the human's ratification. Anything else still stops (D-048).
Approved by: human, 2026-11-22.

## D-055 2026-11-22 Clarifications (D-054) in P2-T1d (architect; conductor approved)
Clarification (D-054) 1: p2 step-fixture mesh setup set_exact_nearest(mesh, True) + apply_grid_hash_cell_rule(mesh,
"occupancy") as the p0 golden run. Clarification (D-054) 2: F-P start states from the p0 golden by value (pointer only).
Clarification (D-054) 3: for an interpolated bracket the step velocity is KELP's LazyLerpField blend (1-alpha) a +
alpha b (KELP's 1e-12 snaps), passed as a RecordVelocity with record = idx_a; a step needs both bracket records (also
backward). Follows KELP; no number, tolerance, gate or expected outcome changed (the earlier K5 wording could not meet
the approved G2.1/G2.2). Report: orchestra/reports/P2-T1d-architect.md.
Approved by: conductor under D-054; for the human's ratification at the next checkpoint.

## D-056 2026-11-22 No natural S3 in the first F-E candidates: widen the search first (conductor, per MERGE_SPEC v1.28 F-E)
Context: P2-T2 rerun scanned 10,200 open-edge candidates (10 and 300 m): (3, 1) 6,765, ALIVE 3,435, (3, 2) never.
v1.28 F-E leaves this to the conductor ("no case is faked").
Decision: one wider scratch search (P2-T2c: all wet levels, fine start grids, distances 0.8-1.2 x dt·|v_n|, corners).
If it finds natural (3, 2) cases, the F-E rule is extended to include that candidate family (clarification under D-054
only if no count/outcome changes; otherwise the human). If none, dropping or replacing the ">= 1 S3" requirement changes
an expected outcome of G2.2/G2.3 and goes to the human.
Approved by: conductor (v1.28 assigns it).

## D-057 2026-11-22 F-E rules: S5, N edge, S3 (human)
Decision (human): (1) S5: start depths 0.25, 0.5, 0.9 x each column's |w[0]|·dt, in the columns with the strongest
upward w[0], excluding the test-crop artefact column (111, 371) (and its rule-4 neighbours); cases labelled by KELP's
outcome; >= 1 case ends at z == 0.0. (2) S2/S3/S8: an open edge with no outflow at a design depth is skipped at that
depth and the skip recorded in the fixture (>= 1 S2 per open edge still required). (3) S3: if the wider search (D-056)
finds no natural case, do not drop the requirement: build S3 on a synthetic forcing case (e.g. from the analytic
golden), velocity, start and dt chosen so all four RK4 stage points stay inside and the end point leaves, labelled by
KELP's outcome. Conductor note to the architect: in steady uniform flow the RK4 end point equals the 4th stage point
exactly, so the synthetic field must vary in space or time (e.g. a convex time profile across a record within the step,
or a non-straight boundary) for S3 to be reachable.
Consequences: architect amendment P2-T1e (v1.28 F-E rules, tolerances status_mapping text), then F-E built and the
golden frozen, then tests frozen, commit, BUILD unattended.
Approved by: human, 2026-11-22.

## D-058 2026-11-22 Natural S3 case accepted; F-E rule extended to its candidate family (conductor, D-056/D-057)
Context: P2-T2c found one natural (3, 2) case among 26.1 M KELP evaluations (W edge, element (127, 1), k = 4; margins
~3e-5 m / ~7e-5 m). D-057 (3) asks for a synthetic case only if no natural case exists.
Decision: use the natural case; no synthetic case now. The F-E rule gains the reproducible candidate family that finds it
(open-edge sweep where the first-stage velocity is outward, 0.80-1.20 x dt·|normal velocity| in 0.01 steps, 5 along-edge
positions, every wet level) so the fixture script re-finds it rather than hard-coding the start; >= 1 S3 unchanged. The
margin is 30-70x the CPU per_step tolerance (1e-6 m); the GPU question is R-009 (Phase 4), with D-057 (3) as fallback.
Approved by: conductor (D-056; adds candidates, changes no count, tolerance or outcome); for the human's ratification.

## D-059 2026-11-22 Clarifications (D-054) in P2-T1e (architect; conductor approved)
Clarification (D-054) 1: glamf/gphif are float64 in the derived mesh (values exact; gphif float32-representable,
checked). Clarification (D-054) 2: backward start on a snapshot: idx_vel = idx_vel_next = idx_a, step velocity record
idx_b; the fork derives alpha and idx_b from its own bracket. Clarification (D-054) 3: labels under "labelled by KELP's
outcome": S5 candidates not reaching the surface -> S1, ALIVE sweep candidates -> S8; F-E self-checks without numbers
(skips listed, replica (3, 2) set equals rk4_step's, non-re-found S3 reported). Report: orchestra/reports/P2-T1e-architect.md.
Approved by: conductor under D-054; for the human's ratification.

## D-060 2026-11-22 Clarifications (D-054) in P2-T3 (test-engineer; conductor approved)
Six readings, listed in orchestra/reports/P2-T3-test-engineer.md "Contract issues": derive_parcels_state reason
acceptance (OUTSIDE->OUTSIDE reasons 1, 2; NOT_RELEASED/BEACHED reason 0); particle_id not reused = retired slot keeps
its id and live ids unique (re-release Phase 3); FREE slots by resetting slot_state; S10 activation emulated in the
status test; F-E cases read from file with only the contract's >= 1 counts asserted; golden_content checks p0/kelp
manifest entries. No number, tolerance, gate or expected outcome changed.
Approved by: conductor under D-054; for the human's ratification.

## D-061 2026-11-22 Clarifications (D-054) in P2-T2d F-E (oracle-keeper; conductor approved)
Clarification (D-054) 1: S3 margins (information, not gated) computed in the translated local plane
x = (lon - lon_SW)·M·cos(lat); the literal v1.28 formula on absolute longitudes errs by ~0.7 m; literal values stored
too. 2: S4 cases stored as twin cases of every S2/S3 case (own row, same start). 3: designed S2/S3/S8 edge element =
largest outward normal velocity at the design depth (first maximum in KELP element order). 4: S8 wall depth = mid-depth
of the level with the largest eastward u. 5: S7 inland points keep row S7 whatever their outcome. No number, tolerance,
gate or expected outcome changed; all v1.28 counts met. Report: orchestra/reports/P2-T2d-oracle-keeper.md.
Approved by: conductor under D-054; for the human's ratification at the next checkpoint.

## D-062 2026-11-22 Test defect in test_g21_step_mesh layout refusal: fix the test construction (conductor, ORCHESTRA s5)
Context: P2-B1 (42/43): test_build_step_mesh_is_deterministic_and_refuses_other_layouts builds a periodic KelpLayout with
dataclasses.replace; the merged Phase 1 KelpLayout.__post_init__ refuses periodic/fold at construction (OPEN-1; a valid
reading of the stub), so the test errors before build_step_mesh. build_step_mesh does raise ValueError (P2-B1 checked).
Decision: test change during BUILD (P2-T3c): build the non-regional layout without __post_init__; asserted outcome
unchanged (ValueError from build_step_mesh). Not changing the Phase 1 refusal (code behaviour change, would need the human).
Re-freeze. Approved by: conductor (ORCHESTRA section 5 test-change rule); listed at the next checkpoint.

## D-063 2026-11-22 Two kelpstep test defects found after P2-B1/B2 merge: fix the tests (conductor, ORCHESTRA s5)
Context: main 16d4c3ff kelpstep 137/139. (1) test_g22_derivation AST scan calls ast.walk(None) for an annotated
assignment without value (filter placed after the walk). (2) test_g22_status skipped-edges test json-decodes info twice
(p2lib already returns a dict). Both masked on the stubs. Decision: P2-T3d fixes the two defects only, asserted outcomes
unchanged, re-freeze. Approved by: conductor (ORCHESTRA section 5 test-change rule); listed at the next checkpoint.

## D-064 2026-11-22 Clarifications (D-054) in P2-T1f (architect; conductor approved)
Context: judgment calls in the P2-B1 / P2-B2 reports, checked against main d409b283 (read-only: _cpu.py, _run.py) and
KELP (nemo_cgrid.py:401-491, integrators.py:143-167, 965-1052, 1187-1237; tracking.py:2842-2904).
Clarification (D-054) 1: "sticky" failure_reason = written once, in the step of ALIVE -> OUTSIDE, never changed
afterwards; inside the step the reason of a failing particle is written unconditionally, as KELP. Equivalent to "set
only where NONE" because every ALIVE slot has reason NONE on the KELP path (release writes NONE; activation changes
the status only; only the step writes a reason, together with OUTSIDE; nothing revives OUTSIDE; user kernels do not
see the codes; the 51/60 reset touches Parcels' state only; RETIRED keeps its codes). MERGE_SPEC v1.12 rules.
2: time_dir other than +1.0 / -1.0 (as float) -> ValueError before any slot changes; the run path passes sign(dt).
v1.24 K5 (3). 3: dt_to_next ignored when vel_next is None (0.0 = KELP's None; steady). v1.16 collapsed bullet.
4: find_elements returns -1 for a non-finite lon or lat, without a search (follows "-1 = in no element"; KELP's search
is undefined there). v1.24 K4. 5: user kernels see exactly the ACTIVE slots (ALIVE and OUTSIDE), not PENDING or
RETIRED. v1.24 K6. 6: a RETIRED slot is never evaluated by a later step and every SoA column keeps its value bit for
bit from the step of its retirement; the mechanism that keeps it out of kelp_rk4_step is implementation-defined.
v1.24 K5 (3), v1.30 U6. Stub docstrings amended to match (src/parcels/gpu/step/interfaces.py,
src/parcels/kelp/run/interfaces.py); no signature, binding, number, tolerance, gate or expected test outcome changed;
the merged code already meets every statement. Report: orchestra/reports/P2-T1f-architect.md.
Approved by: conductor under D-054 (2026-11-22; interfaces checked docstring-only by AST, imports OK); for the human's ratification at the next checkpoint.

## OPEN-30 2026-11-22 Step crossing a snapshot with dt_to_next < dt (architect P2-T1f, out of scope; FOR THE HUMAN)
KELP's run loop falls back to a steady step with a warning (tracking.py:2343-2358); the fork's run path does not, and
its step raises ValueError "step endpoint past next snapshot" (KELP's integrator check). Not reached by any gate run
(dt 1200 s divides 86400; runs start on snapshots). Behaviour change either way -> human. Options: (a) refuse such runs
at setup (K3 (6), like OPEN-20 (a)); (b) follow KELP's fallback. Architect and conductor recommend (a).

## OPEN-31 2026-11-22 Non-finite start positions inside kelp_rk4_step (architect P2-T1f, out of scope; FOR THE HUMAN)
A user kernel writing NaN to x/y (v1.30 U2) sends NaN into KELP's grid-hash search inside the step (undefined cell
index); v1.30 U4 expects S2 (OUTSIDE). No test covers it. Options: (a) contract states the step treats non-finite starts
as in no element (OUTSIDE / INTERPOLATION_FAILED, as find_elements now does), plus a test, in Phase 3; (b) leave as is.
Conductor recommends (a), scheduled with Phase 3 (no Phase 2 gate affected).

## D-065 2026-11-22 P2-B3 not spawned (conductor)
Context: after P2-B1 and P2-B2 merged, every P2-B3 target (test_g21_soa (5), test_g21_trajectory, test_g22_status,
test_g23_user_script, test_g23_run_config execute part, test_g23_user_writes) already passed (kelpstep 137/139, the 2
failures test defects, D-063). Decision: P2-B3 (brief orchestra/briefs/P2-B3-integration-end-to-end.md) not spawned;
the brief is kept for the record. Recorded late, on audit finding A9-2. Approved by: conductor.

## D-066 2026-11-22 Phase 2 gate approved; checkpoint 3 answers (human)
Decision (human): (1) Phase 2 gate PASS-WITH-ISSUES approved; tag gate-P2. (2) Ratified: D-055, D-058, D-059, D-060,
D-061, D-062, D-063, D-064, D-065. (3) OPEN-30: refuse such runs at setup with a clear error (dt must divide the record
spacing and the start lie on the dt grid of a snapshot; exact rule written by the architect in the Phase 3 contract
step). (4) OPEN-31: a NaN / non-finite position marks only that particle as out of domain; contract text and test in
Phase 3. (5) Memory policy: heavy suites take the exclusive machine lock, implemented in the first Phase 3 check.py task
(with A6-1, A6-3, A9-1). Commit trailers: follow CLAUDE.md, no Co-Authored-By (agents and conductor). The human removes
the merged worktrees and oracle/_search_copy.tmp. (6) Next: gate group P2b now (G0.3 CPU baselines stock Parcels + KELP,
G0.4p guard probes), then Phase 3 in a fresh conductor session, first task the check.py evidence fixes + memory lock.
Work unattended until the next checkpoint.
Approved by: human, 2026-11-22.

## D-067 2026-11-22 Benchmark case 1 release points and output location (test-data decision, conductor)
Context: gates.yaml P2b G0.3 names "30 release points, 1k to 2M particles"; the golden release set was replaced (D-020,
D-021). Decision: 30 points drawn by the D-021 rule (open ocean deeper than 350 m, >= 24 cells from every edge, not in
R) at 300 m, seed 20131001, N particles round-robin over the 30 points. Benchmark trajectory outputs under
/home/danliba/bench-runs/ (outside the repo; the derived data folder is data-clerk only), bench JSONs in
orchestra/perf/P2b/. No code behaviour, tolerance or gate changed. Approved by: conductor (TEST-DATA RULE, D-010).

## D-068 2026-11-22 G0.4p accepted; guard fixed; fork CPU path added to the G0.3 report (human)
Decision (human): G0.4p accepted as PASS-WITH-ISSUES. Guard fixed by the human (f6ea1b24, 31b4b687; 61/61 selftests):
F1 git global options (-C, -c, --git-dir, --work-tree), F2 inline-Python chmod and ';' inside python -c (no re-probe
needed), F4 wrapper over-blocking only where a wrapper is executed. F6 noted for ORCHESTRA v0.4. G0.3: also time the
fork's CPU path (ParticleSet.execute with AdvectionRK4_3D_KELP) on the same case-1 setup, report wall-clock and time
per particle-step for all three contenders, and the wall-clock of the existing G2.1 10-day run if recorded.
Consequences: fork_cpu sweep (P2b-T8b, perf-runner) after the stock / KELP sweeps, never concurrently; G0.3 report gets a
third table (report gate; gates.yaml contenders unchanged, the extra row is reported alongside). G2.1 10-day run: not
timed on its own; upper bound from test durations (test_matched_times_are_the_golden_output_times 180.6 s at 9ad009fe,
177.9 s at f78d7f78, incl. setup, 60 state reads and golden comparison, shared lock).
Approved by: human, 2026-11-22.

## D-069 2026-11-22 G0.3 judged by the conductor; Phase 3 starts in this session (human)
Decision (human): if the P2b baselines ran cleanly (machine lock held, nothing else running, all three contenders
measured), the conductor judges G0.3, records numbers and judgement in the P2b report without waiting, tags the P2b
result, updates STATUS and starts Phase 3 in the same session (exception to ORCHESTRA section 5 "one conductor session
per phase"): PLAN, then the architect drafts the Phase 3 contract rows; stop at the Phase 3 contract approval checkpoint
with one summary incl. the P2b benchmark numbers.
Approved by: human, 2026-11-22.

## D-070 2026-11-22 P2b CPU sweeps capped at 1,000,000 particles (human)
Decision (human): stock Parcels, KELP and fork CPU sweeps stop at 1M; 2M deferred to the GPU benchmark (G4.6), where all
contenders run up to 2M. KELP sweep right after the stock 1M run.
Consequences: the stock 2M run (started 17:57) was stopped by the conductor (kill of the worker, 18:01); its JSON
(parcels_stock_2000000.json, status error, exit 241, 246 s) is that stop, not a failure. P2b-T8 then stopped (it read
the stop as a failed command); P2b-T8c runs KELP and fork CPU with --counts 1000 10000 100000 1000000 and writes the
G0.3 report for all three. P2b-T8b superseded.
Approved by: human, 2026-11-22.

## D-071 2026-11-22 Contract v1 Phase 3 rows, part A (architect, P3-T1a)
Context: ORCHESTRA G3.1 / G3.3; D-066 (3)-(5) (OPEN-30, OPEN-31, memory policy decided by the human); D-069; PHASE-P2.md
carried items 1 and 3; brief orchestra/briefs/P3-T1a-architect-phase3-rows.md part A. Stock and fork Parcels have no
checkpoint (`ParticleSet.from_particlefile` raises NotImplementedError) and no repeatdt; v1.13 / v1.19 defer lifetime,
RETIRED -> FREE and sizing to Phase 3.
Decision (proposed): MERGE_SPEC part "Contract v1 (Phase 3 rows)", written for option (a) of each new OPEN item:
(1) v1.32 OPEN-32..OPEN-39 (release queue with a one-day lookahead; capacity from PARCELS_KELP_CAPACITY else the Phase 2
number; no built-in lifetime, a user Delete kernel; G3.1 scope = the KELP SoA, Parcels' data keeps stock semantics;
write_checkpoint / resume_from_checkpoint between execute calls; one atomic uncompressed .npz; the checkpoint's config
on resume, mesh checked by sha256; Repeat stock per user kernel, StopExecution refused, StopAllExecution ends the call).
(2) v1.33 SL1-SL12 slots and releases (lazy RETIRED -> FREE sweep; add offsets ids by the high-water mark; "no particle
moves in memory" as array-pointer and id -> slot checks). (3) v1.34 CK1-CK13 checkpoint content, format, resume and the
bit-identical continuation (new process, abs 0 / rel 0, same build and host). (4) v1.35 R30 (OPEN-30: dt divides every
record spacing and the run start lies on the dt grid of record 0, else ValueError at setup) and R31 (OPEN-31: a
non-finite start marks only that particle OUTSIDE / INTERPOLATION_FAILED, position kept, the step does not raise).
(5) v1.36 new stub file src/parcels/kelp/io/interfaces.py (11 bound names, implementation parcels.kelp.io._io); R31
docstring of kelp_rk4_step (docstring only). (6) v1.37 memory policy MP1-MP6 (heavy suites exclusive machine lock,
gates.yaml top-level `suites` with `heavy` flags; kelpstep heavy) and the check.py evidence task E1-E6 (A6-1, A6-3,
A9-1) for the test-engineer's first Phase 3 task. Dated pointers in v1.12 S2, S12, v1.13, v1.14, v1.16 T4, v1.24 K3,
K5, v1.30 U4. Tolerance proposals in v1.33 / v1.34 (all abs 0, rel 0); tolerances.yaml and the P3 gates by part B
(D-072). No existing number, tolerance, gate, suite, test path, signature, `_CONTRACT_NAMES` list or expected test
outcome changed. Clarifications (D-054): none in part A. Note: MERGE_SPEC.md and gates.yaml are in
tests/MANIFEST.sha256 (re-frozen after approval, as usual).
Report: orchestra/reports/P3-T1a-architect.md.
Approved by: human, 2026-11-22 (checkpoint 1, Phase 3; D-073).

## D-072 2026-11-22 Contract v1 Phase 3 rows, part B (architect, P3-T1b)
Context: ORCHESTRA G3.2a / G3.2b; D-071 (part A) and its marker "Part B: to do" (deferred: output row set, test names
and gates, tolerances.yaml P3, suite flags, K7 accessor pointer); PHASE-P2.md carried items 2 and 4 (P2-AUDIT A1-1,
A2-1, A2-2, A2-4, A3-1, A4-1..A4-3, A5-1, A7-1); RISKS R-006. Facts found: stock Parcels 4.0.4.dev7 and the fork write
Parquet (pyarrow), not zarr, and stock `read_particlefile` refuses any other suffix; stock `execute` writes the initial
output before the KELP setup runs; the p0 analytic goldens are planar and cannot run on the KELP path.
Decision (proposed): MERGE_SPEC part "Contract v1 (Phase 3 rows)" part B (v1.38-v1.44), written for option (a) of each
new OPEN item: (1) v1.38 OPEN-40..OPEN-46: output in stock's Parquet layout (v1.14 I4 amended; ORCHESTRA's "zarr" /
"dims, variables" wording read as Parquet columns and metadata); the KELP codes as two int8 columns and the fork
metadata keys added by the fork's ParticleFile on the KELP path only (stock path unchanged); rows by stock's selection
on Parcels' t (an unreleased particle's first row at its release time, NOT_RELEASED); G3.2b against both the F-E cases
through execute and a new multi-step KELP fixture F-M; the interior analytic case as a new spherical synthetic NEMO case
F-A (closed form, stock and KELP runs); the audit test rows in a new gate group P3a with new gate ids; the record-build
counter as a bound accessor, gated exact. (2) v1.39 O1-O14 (columns, dtypes, values, rows, order, setup before the
initial write, metadata incl. parcels_fork_commit and the resolved W pair, stock reader, schema equality with stock,
restart files). (3) v1.40 SC1-SC7 (count rule, F-E through execute incl. code 51 seen by a user kernel, F-M, F-A, the
closed form, the NaN rule of A4-2, the R31 tests). (4) v1.41 AU1-AU8 (A1-1, A2-4, A4-3, A5-1 tests only; A2-1, A2-2,
A3-1 code fixes toward unchanged rules). (5) v1.42 four bound names in src/parcels/kelp/io/interfaces.py
(`kelp_output_codes`, `kelp_output_metadata`, `parcels_fork_commit`, `kelp_record_builds`; `_CONTRACT_NAMES` 11 -> 15)
and unbound OUTPUT_* constants. (6) v1.43 fixtures F-M, F-A, F-O (oracle-keeper, run-oracle, exclusive machine lock).
(7) v1.44 test map, gate map, suites runloop and output (both heavy) and the BUILD split (first task: test-engineer,
check.py E1-E6 and MP1-MP6). gates.yaml: groups P3 (G3.1, G3.2a, G3.2b, G3.2c kind R, G3.3) and P3a (G0.1a, G0.6a,
G1.1b, G2.1a, G2.2a, G2.3a); the Phase 3 gate passes iff `gates P3a` and `gates P3` PASS and G3.2c is judged.
tolerances.yaml: groups P3 and P3a (part A's proposals unchanged; step_grid and nonfinite_start exact; F-A positions h
1e-5 m, v 1e-6 m; F-E positions 1e-6 m as P2.G2.2). GPU math mode: v1.17 unchanged; every P3 / P3a gate gpu false.
Dated pointers: v1.12 dtypes bullet, v1.14 I4, v1.18 PK4, v1.24 K7, v1.25 C6, v1.26 F3, F5. Clarification (D-054): one,
v1.26 F3 "a W file whose time axis equals the fieldset's" means the decoded record times are equal element by element
(not only the record count; audit A2-1; the code must follow). No existing number, tolerance, metric, subset, horizon,
gate, suite flag, test path, signature or expected test outcome changed; no part-A rule changed. Note: MERGE_SPEC.md,
gates.yaml and tolerances.yaml are in tests/MANIFEST.sha256 (re-frozen after approval, as usual).
Report: returned to the conductor (P3-T1b final message).
Approved by: human, 2026-11-22 (checkpoint 1, Phase 3; D-073).

## D-073 2026-11-22 Phase 3 contract approved (human, checkpoint 1)
OPEN-32..OPEN-46 all decided as option (a), as the rows of v1.32-v1.44 are written. The D-054 clarification of v1.26 F3
(P3-T1b) is ratified: a W file's decoded record times must equal the fieldset's one by one; the count-only check is
fixed in BUILD (AU6). G3.2c (R gate, reported numbers) is kept. D-071 and D-072 approved. Next: the architect turns the
DRAFT marks into "approved" (no other change), the test-engineer re-freezes tests/MANIFEST.sha256, commit, then
REFERENCES & TESTS and BUILD unattended until the next checkpoint. The next summary shows the full G0.3 CPU table
(three contenders, 1k-1M) and the path of the benchmark plot.
Approved by: human, 2026-11-22.

## D-074 2026-11-22 Fork CPU fixed startup (~173 s vs 17 s stock): breakdown, caching, G4.6 number (human)
Human note: break down the fork CPU's fixed startup per run (mesh / forcing load, Numba compile, cache misses),
enable Numba caching, and add a startup-time number to the G4.6 benchmark report; Phase 4, earlier if cheap.
Facts (conductor, 2026-11-22): parcels.gpu.step already uses @njit(cache=True) (_cgrid.py, _search.py); the P2b sweep
ran after a warm-up run (bench/README.md), so a cold compile is not expected in the 173 s; the fixed part was derived
from execute_s (1k execute minus the marginal cost), so it includes K3 setup (mesh conversion, step mesh, forcing
records) and output inside execute. Plan: (1) now, cheap: perf-runner task P3-P1 profiles one fork_cpu 1k run
(exclusive lock, after the P3 fixture runs) with per-phase timers / cProfile only, no code change: imports, fieldset,
K3 steps (config, mesh conversion, node check, step mesh, file_times, W check, record builds), first-call Numba
dispatch (cache hit or miss: NUMBA_DEBUG_CACHE), per-step loop, output writes; cold vs warm cache. (2) Any fix
(caching of compiled code not yet cached, a cached step mesh / converted mesh) is a BUILD task after the breakdown,
inside a Phase 3 or Phase 4 brief, owner by module. (3) Phase 4 contract step: the architect adds a startup-time
number (cold and warm cache) to the G4.6 report requirements and bench JSON. No tolerance or gate changes now.
Approved by: human, 2026-11-22.
