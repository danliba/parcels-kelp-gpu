# P4-W2 — integration-engineer — WF3 environment, wyatt_gpu bench contender, 1k smoke

Cost: 57,858 tokens, 27 tool uses, 719 s.
Brief: orchestra/briefs/P4-W2-integration-wyatt-env-adapter.md. Branch worktree-agent-a415e3e7af852675a, commit 40a911ab
(bench/bench.py, bench/worker.py, bench/README.md). 1 of 3 install attempts; no failing smoke run.

Environment (/home/danliba/parcels-wyatt-env): torch pinned ==2.14.1 (cu126 index, newest cp312 wheel), pixi.lock kept;
installed under the memory cap in 2 min 35 s. torch 2.14.1+cu126, CUDA 12.6, torch.cuda.is_available() True, RTX 2060.
`import parcels` resolves to the clone's source tree (parcels-wyatt, bc714add), no CuPy imported, __version__ "unknown".
Fork SHA bc714add26d31b8d93c08c6a1561d2d28c68d5d4. pixi.toml warns on the deprecated [system-requirements] table.
Disk (limit 15 GB, not exceeded; nothing deleted): env incl. .cache/uv 7.9 GB; clone 173 MB; ~/.cache/rattler 3.29 GB
before, 2.7 GB after (shrank; cause not checked). Install total ~8.1 GB. Scratch file /home/danliba/bench-runs/.rattler_before.

Adapter: CONTENDERS wyatt_gpu runs the env's own python with PYTHONPATH = the clone's source tree; machine lock exclusive
then gpu lock; environment block carries fork SHA / clone dirty / bench repo commit. worker.run_wyatt_gpu: stock case-1
path, to_windowed_arrays(torch, device="cuda", prefetcher=NoPrefetcher), torch DeleteOnError, synchronize at timed
boundaries, perf_counter only; JSON records prefetcher, VRAM peaks, versions. Existing contenders unchanged.

Smoke 1k x 1 day (/home/danliba/bench-runs/P4-W2):
| contender | status | execute_s | notes |
|---|---|---|---|
| wyatt_gpu | ok | 16.88 | setup 19.97 s; RSS 3.25 GB; VRAM 1.04 GB allocated / reserved; 0 deleted |
| parcels_stock | ok | 3.00 | RSS 2.36 GB |
| fork_gpu | ok | 50.61 | "still ok" check; includes cold JIT in the worktree (not a perf figure) |
Wyatt vs stock final positions: max horizontal 0.0 m, max dz 0.0. Conductor check: both outputs store x / y / z as float32
(so identical at output precision, ~1 m), particles moved 1.2-12.9 km (median 5.9 km), 30 distinct trajectories
(bench case 1). The fork's torch-on-CUDA path ran without error.

Tests: harness 72/72 (seq 84, agent); gpu clock scan 6/6; fork_gpu 1k ok.
Merge check (conductor): verify_manifests branch (3 files, 0 outside engineering paths) and check OK; harness 72/72
seq 85 at 40a911ab. Merged into main as 06aa7879.
Not done: sizes above 1k (P4-P1b); cache removal (needs the human).
