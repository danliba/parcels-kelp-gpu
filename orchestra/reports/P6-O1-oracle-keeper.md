# P6-O1 staging fixtures F-SUN and F-KZ — oracle-keeper (sonnet, medium)
Brief: briefs/P6-O1-oracle-keeper-sun-kz.md · Main checkout · Commits: scripts committed by the conductor

## Result
PASS — both fixtures built in STAGING (~/data/staging/p6/), every self-check PASS; nothing in ~/data/golden, no
manifest, no freeze; no guard refusal; each script ran once.

## Scripts
oracle/p6/sun_reference.py, oracle/p6/kz_files.py (no fork / kelp / tools import); run as
`orchestra/bin/run python <script> --out <dir>`.

## F-SUN ~/data/staging/p6/sun/
sun_reference.npz (11,464 B, dfc6606f0a3d35537453663f3046c97dcc040ddf4eb0327c065d3c2901f9e023), sun_reference.json
(7,235 B, 02f8074bb77ce3e868a3b5681cff3843a61fccef57fbdf8bd385fde46b1ebba6), SELFCHECK.txt "all PASS".
Meeus-based NOAA Solar Calculator from published equations (Meeus ch. 7, 22, 25, 28), one refinement as NOAA's JS.
Longitude east-positive, UTC, s since 2013-10-01T12:00:00 (clock origin); arrays (point, date, k), k ∈ {d−1, d, d+1}
(SN2); zenith 90.833° main, 90.0° extra; solar noon. Points: derived-mesh T points (j, i) = (0,0), (0,372), (389,0),
(389,372), (195,186) ("four corners and centre", SN1 / G6.3). Dates: first day of each month 2013 (tolerances text; SN1
says only "12 dates": small wording mismatch, not a conflict).
Self-checks PASS: sunrise < noon < sunset everywhere; equinox equator day length 11.9975 h (z 90°), 12.1086 h (z 90.833°);
30 S solstice 10.2132 h (Jun), 14.082 h (Dec); London 2013-06-21 sunrise 223.11 min, sunset 1221.56 min vs 223 / 1221
(timeanddate values recalled from memory, not fetched: weaker check); finite; SW-corner sunset crosses 24:00 UTC.

## F-KZ ~/data/staging/p6/kz/
kz_constant.nc (2,507,953 B, 6c8bfe1e…27d9), kz_linear.nc (2,516,899 B, 5ec418fb…0601), kz_curved.nc (2,514,282 B,
bf9b462d…bcf7): votkeavt float32 (time_counter, depthw, y, x) = (2, 50, 390, 373), NEMO gridKZ style, nav_lon / nav_lat,
1-based x / y, depthw = gdepw_1d, time from the first two W-file records (24 h), _FillValue 1.0e20.
Expected cleaned arrays kz_expected_{constant,linear,curved}.npy (58,188,128 B each; c1abc8a5…51e0, 26e90d9f…7af6,
1926e663…60f6); kz_columns.npz (zw, H_e, nlev_e; 45a89507…0769); kz_injected_*.npz (defect positions); summary.json;
SELFCHECK.txt "all PASS". Staging ~240 MB.
Profiles: constant K = 1e-3·(1+r); linear K = (1e-4 + 1e-5·z)·(1+r); curved K = 1e-5 + 0.1·exp(−((z−z0)/4)²), z0 = 30 m
(r0), 35 m (r1). W depths from the Fix_W formulas on the derived mesh; valid W points k < nlev_e (floor point not in the
file, as NEMO). Defects: fill at land and k >= nlev_e (1,784,719 per record), 150 negatives (−1e-3) per record, one
all-fill wet column, 10 NaN (curved r1).
Self-checks PASS: fill / negative / NaN counts; cleaned == expected bitwise (separate code path); wet points cleaning to
0 (394 / 394 / 404); all-fill column -> 0; constant max |K''| 0; linear K' 1.0000001e-5; curved discrete max |K''| 0.00371;
time spacing 24 h.

## Open points (agent's)
- Curved file: discrete |K''| only 0.0037 (layers near 30 m thicker than 4 m); n > 1 needs c_curv < ~4.5 at dt 1200 s
  (c_curv is a run setting / test input). Use a small c_curv in the test, or a sharper profile.
- The contract names no variable / dimension names for synthetic files: votkeavt / depthw used (kz_variable, kz_file are
  settings).
- KZ4: the file has no floor point (NEMO omits it); H_e is in kz_columns.npz.

## Conductor notes for CP2
- _FillValue 1.0e20 differs from the real NEMO gridKZ value 9.96921e36 (PHASE6-DECISIONS sec. 6); KZ3 reads _FillValue
  from the file, so both work, but the test set has no file with NEMO's value.
- The London check is from memory; the other checks are internal or textbook.
Cost: 56,892 tokens, 11 tool uses, 160.7 s (agent usage).

# P6-O1b PROVENANCE for F-SUN and F-KZ (before the lock; D-286) — oracle-keeper
Brief: briefs/P6-O1b-oracle-keeper-fsun-fkz-provenance.md
- **New files in golden and staging, byte-identical:**
  - sun/PROVENANCE.json (3,653 B, 9faf10d3…5335) and sun/PROVENANCE.md (1,949 B, 9ff6fc8a…6c8b);
  - kz/PROVENANCE.json (6,061 B, 28764a8d…725c) and kz/PROVENANCE.md (3,363 B, 926584ea…019d).
- **Contents:**
  - builder P6-O1 at cef57ead; script sha256 sun_reference.py 1981c194…0e01 and kz_files.py c704edfc…057b;
  - the command; the environment (python 3.13.18, numpy 2.5.4, netCDF4 1.7.5);
  - the kz input mesh_mask 296c1ed8…7e8b (= the value in temperature_r2);
  - every file's size and sha256; the method facts and self-checks from P6-O1; approvals D-276 Q7 and D-286.
- **Reproduction** (detached worktree ~/bench-runs/p6-o1b/wt at cef57ead, output to the scratchpad): sun 3/3 and kz
  12/12 files byte-identical to golden, including the .nc files; self-checks all PASS.
  kz_injected_constant.npz = kz_injected_linear.npz by design (the same defect positions; recorded).
- **Index:** "Addendum, P6-O1b" appended to ~/data/golden/p6/PROVENANCE.md; the old table was not edited.
- **Process slip:** one `sed -i` on the agent's own scratchpad copy, to fix a mistyped digit of a hash before copying.
  No golden file was edited in place. The final hash equals `git show cef57ead:oracle/p6/kz_files.py | sha256sum`
  (conductor re-checked).
- No guard refusals. The worktree ~/bench-runs/p6-o1b/wt is left registered (housekeeping).
- **Conductor checks:**
  - golden = staging for sun/ and kz/ (sorted sha256 listings);
  - the kz_files.py hash matches git;
  - golden/p6 holds 71 files (66 + 4 + the index).
Cost: 55,947 tokens, 18 tool uses, 165.7 s (agent usage).
