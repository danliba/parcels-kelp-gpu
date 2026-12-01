# P4-W2 — integration-engineer — Wyatt's fork: environment install, wyatt_gpu bench contender, 1k smoke (D-147, D-153, D-154)

**Status: READY (2026-12-01).** Base: main bdc51b8d. No heavy suite or perf run is active (P4-P1 finished); the
conductor runs nothing heavy while you install.

**Goal.**
1. Install the separate environment for Wyatt Sieminski's fork from the proposal /home/danliba/parcels-wyatt-env/pixi.toml
   (P4-W1), outside the repo: Python 3.12, the fork's conda-forge dependencies at its pins, torch from the PyTorch cu126
   index, NO CuPy, the fork from source via PYTHONPATH (/home/danliba/parcels-wyatt/src, checkout bc714add; no editable
   install, the fork's build backend is not run). Before installing, pin torch in pixi.toml to the version the solver
   picks (e.g. `pixi search` / a solve), then install; keep pixi.lock in /home/danliba/parcels-wyatt-env.
   Run the install under the memory cap: `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G pixi install --manifest-path /home/danliba/parcels-wyatt-env/pixi.toml`.
   Using pixi directly is allowed ONLY for this environment (manifest path above); everything about our repo still goes
   through orchestra/bin/run.
2. Confirm first, before anything else: in that env, `torch.cuda.is_available()` is True, the device name (RTX 2060),
   torch / CUDA versions; `import parcels` resolves to /home/danliba/parcels-wyatt/src and imports without CuPy.
3. Measure disk: `du -sh /home/danliba/parcels-wyatt-env /home/danliba/parcels-wyatt` plus the pixi / rattler cache
   growth (~/.cache/rattler before vs after). If the total exceeds 15 GB: STOP, report the numbers (human checkpoint).
   Do not delete any cache or file yourself (deletion needs the human; the conductor asks).
4. Add a bench contender `wyatt_gpu` in bench/ (bench.py CONTENDERS + worker.py), a thin adapter, no fork code copied
   (WF1, WF2): bench case 1 exactly as `run_parcels` builds the stock path (nemo_to_sgrid, from_sgrid_conventions,
   ParticleFile output every 4 h, AdvectionRK4_3D + an array-API DeleteOnError, dt 1200 s), then
   fieldset.to_windowed_arrays(torch, device="cuda") with the NoPrefetcher (default; record which prefetcher in the JSON),
   torch.cuda.synchronize() before every timed boundary, time.perf_counter only (the clock scan reads bench/**),
   peak VRAM via torch.cuda.max_memory_allocated / max_memory_reserved, versions (torch, CUDA, fork SHA bc714add) in the
   environment block. The worker for wyatt_gpu runs in the WF3 env (launch it with
   `pixi run --manifest-path /home/danliba/parcels-wyatt-env/pixi.toml python ...` or the env's python), holding the gpu
   lock like fork_gpu. If a launcher inside orchestra/bin/ would be needed: stop and report (you may not write it).
   Existing contenders must behave exactly as before.
5. Smoke: `orchestra/bin/run python bench/bench.py run --contender wyatt_gpu --n 1000 --days 1 --json-dir /home/danliba/bench-runs/P4-W2`
   (NOT into orchestra/perf/P4-G4.6), and stock Parcels at the same 1k x 1 day into the same dir; report both, with
   the final positions' max horizontal difference wyatt vs stock (read both outputs; no new tooling in the repo beyond
   the adapter — a scratch comparison outside the repo is fine). The fork's own torch-on-CUDA path is untested by its
   suite (P4-W1): if it fails, report the traceback and the smallest failing step; do not patch the fork.

**Files to read.** orchestra/briefs/_common.md; orchestra/reports/P4-W1-integration-engineer.md; orchestra/DECISIONS.md
D-147, D-153, D-154 (grep "^## D-14[7]\|^## D-15[34]"); bench/README.md, bench/bench.py, bench/worker.py, bench/release.py;
MERGE_SPEC rows WF1-WF3 and BR1-BR5 (grep "^| WF", "^| BR"); in the fork (read only): src/parcels/ (to_windowed_arrays,
prefetchers, kernels), tests/test_array_api_end_to_end.py, tests/test_gpu_curvilinear.py.

**Files you may write.** In your worktree: bench/bench.py, bench/worker.py, bench/README.md (a wyatt_gpu section).
Outside the repo: /home/danliba/parcels-wyatt-env/ (pixi.toml torch pin, pixi.lock, env), /home/danliba/bench-runs/P4-W2/,
/home/danliba/bench-runs/wyatt_gpu/. Never write /home/danliba/parcels-wyatt (the clone), src/, tests/, orchestra/.

**Contract sections.** MERGE_SPEC WF1-WF3, BR1-BR5; tolerances.yaml P4.G4.5 clock_scan (bench/** scanned).
**Tests that must pass** (in your worktree, one at a time):
- `orchestra/bin/run python tests/check.py suite harness --task P4-W2` (locks; no new failures vs main);
- gpu clock scan: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider tests/contract/gpu/test_g45_clock_scan.py` with ORCHESTRA_GPU_LOCK=held for that command only;
- a fork_gpu 1k x 1 day bench run still ok (json dir /home/danliba/bench-runs/P4-W2).
**Attempt budget.** 3 install attempts; 5 failing smoke runs per signature.
**Dependencies.** main bdc51b8d (P4-P1 done).
**Out of scope.** The P4-P1b sizes (10k-2M); the G4.6 report; patching the fork; deleting caches; our pixi.toml / lockfile.
**Commits.** Commit the bench/ changes on your branch. No Co-Authored-By trailer.
**Report.** Final message (ORCHESTRA section 8): branch + commit; torch / CUDA versions and the pin; is_available result;
disk numbers (env, clone, caches, total); smoke results (status, execute_s, VRAM peak, wyatt-vs-stock max difference);
test results files; not done. Hand it back once. Saved by the conductor as orchestra/reports/P4-W2-integration-engineer.md.
