# P3-P1 fork CPU startup profile (D-074), no code change
Commit c89e51da. fork_cpu 1000 particles; stock_10d comparison. All runs exit 0, all 1000 alive, 0 deleted.
Lock: every run under `orchestra/bin/lock.py machine --exclusive`. Peak RSS from /usr/bin/time (whole lock-wrapped tree).
Governor and .wslconfig not readable (WSL2); MemTotal 8.09 GB per the bench env_block convention. ORCHESTRA.md section 7 has no environment block, so the bench fields are used.

| component | seconds warm 10 d (cProfile) | seconds warm 1 d (cProfile) | seconds cold 1 d (cProfile) | share of fixed cost |
|---|---|---|---|---|
| import (worker) | 0.37 | 1.67 | 0.46 | n/a |
| setup (fieldset, ParticleSet, K3 setup) | 18.6 | 10.1 | 5.3 | see note |
| execute | 194.9 | 21.4 | 57.5 | see note |
| of which kelp_rk4_step / _stage_vels genexpr (`gpu/step/_cpu.py:366`) | 116.5 | n/a | n/a | per-step |
| of which _blend_record (`kelp/run/_run.py:720`) | 46.7 | n/a | n/a | per-step |
| of which `_setup` (K3, `kelp/run/_run.py:608`) | 5.0 | n/a | n/a | fixed |
| of which build_step_mesh | 2.2 | n/a | n/a | fixed |
| of which convert_mesh | 1.4 | n/a | n/a | fixed |
| of which _resolve_setup_config | 2.7 | n/a | n/a | fixed |
| forcing read / fillna (xarray) | 14.5 | n/a | n/a | fixed or per-record |
| ParticleFile.write (61 calls) | 0.12 | n/a | n/a | per-output |
| Numba cache load (load_overload) | 0.50 | n/a | n/a | fixed |

Warm 1 d without cProfile (NUMBA_DEBUG_CACHE=1): setup 2.8 s, execute 20.0 s, import 0.26 s.
Cold 1 d (empty NUMBA_CACHE_DIR, cProfile): execute 57.5 s, setup 5.3 s. Repeat in the same dir (warm, cProfile): execute 20.0 s. Compile cost about 37.5 s.

Cache: the warm run shows 7 index loads and 7 data loads from `/home/danliba/parcels-gpu/.numba_cache` (module `step_934d65019cd4dde...`), 0 misses. `orchestra/bin/run` sets `NUMBA_CACHE_DIR=$REPO/.numba_cache` (hard-coded; overriding needs `run env NUMBA_CACHE_DIR=...`).

Import (`-X importtime`, top cumulative): fork `import parcels` 0.65 s (parcels._core.fieldset 0.54, cf_xarray 0.44, xarray 0.40); stock `import parcels` 2.14 s (pandas 0.99, pyarrow 0.68, parcels._core.fieldset 1.66).

Stock 10 d (cProfile, run-oracle): execute 41.7 s (profile total 35.8 s); setup 3.4 s. Kernel time dominated by `xgrid.search` and `_gather_corners` (xarray isel).

Note on the fixed-cost split: the 1 d execute (21.4 s, 72 steps) and the 10 d execute (194.9 s, 720 steps) differ by about 19 s per simulated day, so most of the 10 d execute scales with steps, not with a per-run fixed cost. The P2b "fixed cost about 173 s" derivation does not match these measurements.

Candidate fixes (proposed, not made), ranked by expected saving on 10 d 1k:
1. Vectorise the `_stage_vels` blend and `_blend_record` (about 160 s of 195 s profiled).
2. Compute stage blends once per step in a numba kernel (same target as 1).
3. Persist converted mesh and step mesh across runs (about 10 s per run).
4. Avoid repeated xarray fillna and netCDF reads of forcing (about 14 s per run).
5. Keep the numba cache warm (already warm; cold costs about 37 s once per checkout).
