# P6-B9n numerics-engineer: tasks 3 and 4 on the new temperature code (D-310; NOT to be merged into main)
Read orchestra/briefs/_phase6.md, D-308 to D-313, and the reports P6-B8i, P6-B4i, P6-B4n, P6-B3b, P6-B3c, P6-T2s first.

**Goal.** One branch that holds trilinear temperature + egg development (p6-b8n) together with the sun table (task 3) and the vertical random walk
with its Kz ring (task 4), with every behaviour of each side kept.
**Start.** In your worktree: branch p6-b9n at the tip of p6-b8-trial. Merge, in this order, with ordinary merge commits:
1. ae6474fd (task 4 on task 3), 2. 8f9ee15a (S1 fix), 3. p6-t2s-tests e7eab5df (tests).
The tests merge without conflicts with the v2.02 tests. If a conflict appears in tests/ or orchestra/, stop and report; you may not resolve it.
**Conflicts expected** in src/parcels/gpu/bio/_bcore.py, _bio.py, gpu/cuda/bio/_biodev.py, gpu/device/_device.py, kelp/_conversion.py. Resolve
them with Edit. Both sides stay: sampling needs lon, lat and t_axes; the walk needs its file-mode arguments, ring and counts; the sun needs its
table and event hours; convert_mesh keeps one copy of glamt, gphit, gdept_1d. The order of B (BS8) does not change.
**Watch.** Kernel parameter block <= 4,096 B: read the real size from the PTX and report it (3,904 B expected). If it is over: stop and report,
no redesign. Plan bytes = ledger, with bio_t_axes, the Kz ring and the sun tables all counted. CPU twin and device keep one source.
**Contract.** MERGE_SPEC v2.02: TS2-TS4, GR7-GR9, BS8, BS9, SN, KZ, RW, IF5, DM.
**Tests** (`orchestra/bin/run python tests/check.py suite <name> --task P6-B9n`, ORCHESTRA_LOCK_TIMEOUT=21600, in the background, no polling):
bio (full), biogpu --gpu (full). Expect to wait behind the G1 / G2 runs. The gpu, runloop and stream suites are run afterwards by the conductor.
Known, not a fault of this merge: tests of the retired T-cell rule (test_g61_no_land_value.py, test_g62_no_land_value_run.py).
**Write.** The five files above, plus src/parcels/kelp/run/_run.py if the merge needs it. No interfaces, tests, contracts or bench.
**Attempts.** 3 per failing cause; then stop and report. A failing tolerance: stop, report, change nothing.
**Rules.** Edit or Write for file changes; no `sed -i`, no heredocs, no push, no reset, no co-author trailer. After a guard refusal: log it, never
retry it another way. No long waits in a loop; keep turns for the report.
**Report** (final message): commits, how each conflict was resolved, results with ids, parameter bytes, plan against ledger, open points, slips.
