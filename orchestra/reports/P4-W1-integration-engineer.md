# P4-W1 — integration-engineer — Wyatt Sieminski's fork at bc714add: pins and environment proposal (reading only)

Cost: 56,193 tokens, 20 tool uses, 141 s.
Clone /home/danliba/parcels-wyatt (bc714add, array-api, 173 MB); proposal /home/danliba/parcels-wyatt-env/pixi.toml
(written, not installed). Nothing installed, nothing of the fork run, nothing in the repo.

Pins (pyproject / pixi.toml at bc714add): python >=3.11; numpy >=2.3.0; xarray >=2025.8.0; zarr >=3.1; netCDF4 >=1.6.0;
dask >=2025.7.0; pandas >=2.3; polars >=1.32.0; pyarrow >=21.0.0; uxarray >=2026.04.1; array-api-compat >=1.11;
cf_xarray >=0.10.0; cftime >=1.6.3; pooch, tabulate, tqdm; setuptools-scm build. torch not in pyproject: pixi feature
torch-cuda12 = conda-forge pytorch-gpu "*" + cuda-version 12.*; cupy only in feature gpu-cuda12. No lockfile. No cupy in
the torch path (src/ hits are docstrings and a name check).
Discrepancy with the human's note: tests/test_array_api_end_to_end.py is torch-capable and cupy-free, but it runs torch on
the CPU device; tests/test_gpu_curvilinear.py is CuPy-only (importorskip cupy, to_windowed_arrays(cupy)). So the fork's own
suite does not exercise torch on CUDA. Public API for that: fieldset.to_windowed_arrays(torch, device="cuda") (or
to_chunk_cached_arrays), SGRID only.
Adapter for case 1: bench/worker.py run_parcels already builds the stock path (nemo_to_sgrid, from_sgrid_conventions,
ParticleFile parquet every 4 h, AdvectionRK4_3D + DeleteOnError, 10 days, dt 1200 s); add to_windowed_arrays(torch,
"cuda"), an array-API DeleteOnError, torch.cuda.synchronize around execute, versions + bc714add SHA; report the
prefetcher used (NoPrefetcher for a conservative run). Not like for like: stock scheme (R-010, R-011), eager torch ops,
float32 positions by default, torch libm 1-ulp differences, 6 GB VRAM at 2M.
Proposed env: Python 3.12; conda-forge deps at the pins; torch from the PyPI cu126 index (unpinned in the draft); no CuPy;
the fork from source via PYTHONPATH (no editable install, so its build backend is not run).
Disk estimate (not measured): installed ~8-9.5 GB; caches ~5-6.5 GB; total ~12-13 GB, worst ~14 GB (limit 15 GB);
~9-10 GB steady state after removing the uv cache (/home/danliba/parcels-wyatt-env/.cache) and cleaning the rattler cache.
Risks: running the fork (any bench run imports its code) is running untrusted code; torch-on-CUDA path untested by its
suite; unpinned torch + exclude-newer 5d -> record pixi.lock; uxarray pulls a large stack; confirm torch.cuda.is_available()
first. nvidia-smi shows driver 621.40 (STATUS said 621.24).
