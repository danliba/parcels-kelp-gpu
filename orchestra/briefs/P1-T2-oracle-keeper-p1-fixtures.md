# P1-T2 Phase 1 fixtures — oracle-keeper (sonnet, medium), main checkout
Goal: produce the Phase 1 fixtures of MERGE_SPEC v1.9 under /home/danliba/data/golden/p1/ from unmodified KELP and the
Fix_W.ipynb formulas, then freeze the golden manifest. Approval: D-043 (conductor's sanity check; no chattr).
Produce now: kelp_reader/{PROVENANCE.json, static.npz, rec000.npz, rec010.npz} and fixw/{PROVENANCE.json,
fixw_20131001_peru.nc}. NOT now: fixw/W_2013-10fc_peru.nc (G1.4b, after the Phase 4 gate, D-027).
Scripts (new, in oracle/; run only via `/home/danliba/parcels-gpu/orchestra/bin/run-oracle python oracle/<script>.py`):
- oracle/fixture_kelp_reader.py: exactly as MERGE_SPEC v1.9 "How the KELP arrays are made": NemoReader.load_mesh
  (cgrid, shrunk, as tests/contract/kelp_dump.py), open_dataset on the W10 crop (Fdrift3D), reproduce
  _read_nemo_cgrid_3d with KELP's own _read_raster, nemo_cgrid_thickness, nemo_cgrid_w_from_continuity keeping float64
  intermediates; assert bit-equality of w (cast to the velocity dtype) and u, v with read_velocities(...) for records 0
  and 10, else STOP and report (the fixture would not be KELP's). Names, shapes, dtypes exactly as v1.9.
- oracle/fixture_fixw.py: Fix_W cells 10-14 and 18-19 on raw /home/danliba/data/raw/W_2013-10.nc record 0, W decoded
  first per MERGE_SPEC v1.7 L2 (fill 9.96921e36 / _FillValue and NaN -> land; OPEN-5), H_bottom via oracle/fixw_mesh.py
  (cells 4-6, raw mbathy), then sliced to the Peru crop (MERGE_SPEC section 3 slice). Variables, dims and dtypes as v1.9.
  Answer and record in fixw/PROVENANCE.json (OPEN-4, D-042): (1) which z cell 13 uses (open /home/danliba/data/raw/
  Fix_W.ipynb read-only and quote the cell source); (2) whether the notebook masks the floor interface; (3) xarray's
  summation order for H_bottom (and that your reproduction uses the same); (4) the notebook's output variable name;
  (5) the fill decoding applied. Report the floor values (k = mbathy_raw) min/max/count: per D-042 they are reported,
  not gated.
- Each PROVENANCE.json: inputs with sha256 (from ~/data/derived/p0/MANIFEST.sha256 and ~/data/raw/README.md; re-hash
  what you read), KELP version, script path and git commit, env versions, exact commands, created_utc.
Self-checks (in the scripts, and in your report): no NaN/inf in any fixture array; no value > 1e30 in fixw; w_cont[nlev]
== 0 and below at wet columns; |w_cont[0]| distribution summary; volume > 0 at wet cells; partial_bottom cells have
volume < area*dzw[nlev-1]; W_fixed at depthw = 0 is 0 at wet columns; sizes per file (total expected ~1 GB).
Then: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze golden` and `... check` (the tests
scope will still show the 3 contract + 2 new-scope mismatches: expected, the test-engineer re-freezes; any golden line
is not expected).
Guard note: literal absolute paths in every Bash command that writes files (no shell variables, no reliance on cd).
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md sections 3, 6, 8 and v1.1, v1.5-v1.9;
orchestra/DECISIONS.md D-013, D-014, D-042, D-043; tests/contract/kelp_dump.py; oracle/fixw_mesh.py,
oracle/golden_provenance.py (reuse its helpers); E/kelp/readers/nemo/reader.py:700-760, _vertical.py:74-151,
_mesh.py:200-258; /home/danliba/data/raw/Fix_W.ipynb (cells 4-19 only).
Files you may write: oracle/fixture_kelp_reader.py, oracle/fixture_fixw.py (new; oracle/README.md one line each);
/home/danliba/data/golden/p1/** (new files only); tests/golden/MANIFEST.sha256 (via freeze only).
Tests that must pass: the scripts' self-checks; verify_manifests check with no golden mismatch.
Attempt budget: 3 runs per script. Dependencies: contract v1 approved (D-042), P1-T1c folded in.
Out of scope: the month file; G1.3 GLORYS W (existing derived crop); tests; any contract change (a contract gap: stop
and report). Do not modify ~/data/golden/p0.
Report path: final message -> orchestra/reports/P1-T2-oracle-keeper.md (conductor saves): files with sizes and sha256,
self-check results, OPEN-4 answers (1)-(5) with quotes, floor-value summary, anything that contradicts the contract.
