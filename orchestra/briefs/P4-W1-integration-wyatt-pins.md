# P4-W1 — integration-engineer — read Wyatt Sieminski's fork at bc714add: pins, environment proposal (D-147, D-153); NO install

**Goal (reading only).**
1. Clone https://github.com/wyatt-fluidnumerics/Parcels-gpu into /home/danliba/parcels-wyatt (outside the repo; new,
   empty directory) and check out commit bc714add (branch array-api). This is untrusted downloaded code: do NOT run any of
   it (no pip / pixi / python on its files, no hooks, no build); read files only.
2. Report its dependency pins at bc714add: every pyproject.toml / pixi.toml / environment*.yml / requirements*.txt /
   setup.cfg (python version, numpy, torch version and CUDA variant, xarray / zarr / netcdf, anything else), and whether
   any torch-backend path imports cupy (human: its torch tests do not).
3. Read tests/test_gpu_curvilinear.py and tests/test_array_api_end_to_end.py: how a curvilinear NEMO-layout C-grid
   FieldSet is built, how the torch backend is selected, which kernel (AdvectionRK4_3D) and which output path. Say what a
   bench adapter needs to run bench case 1 (W10 derived forcing + Peru mesh files under ~/data/derived/p0, 30 release
   points round robin at 300 m, dt 1200 s, 10 days, output every 4 h) with this fork, and what cannot be like for like.
4. Propose (write, do not install) /home/danliba/parcels-wyatt-env/pixi.toml: its own workspace, Python + PyTorch CUDA 12.x
   wheels (driver 621.24) + the fork's dependencies at the pins, no CuPy, the fork installed from the clone in editable or
   path mode. Estimate disk: installed env and download cache (from the package sizes you can read in metadata or the
   pinned versions; say how you estimated). Hard limit 15 GB total (D-153): if the estimate exceeds it, say so.
**Files you may write.** /home/danliba/parcels-wyatt/ (the clone, unmodified), /home/danliba/parcels-wyatt-env/pixi.toml.
Nothing in the repo. No commits anywhere.
**Rules.** No install, no solve that downloads packages, no running the fork's code. The perf / VERIFY runs may be
active: this task is light; keep it so. Never kill processes.
**Report.** Final message: the pins table, the test reading (3), the proposed pixi.toml (inline), the disk estimate, and
risks. Hand it back exactly once.
