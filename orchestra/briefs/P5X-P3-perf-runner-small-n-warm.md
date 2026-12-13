# P5X-P3 — perf-runner — does data loading explain the old slow small-N runs? Then re-time 1k-100k, all codes, same conditions (D-237)

**Goal.** P5X-P1's fork GPU month runs (just after a 24 GB backup had read the disk) were far faster than the earlier
single runs (10k 108.86 s, 100k 183.17 s at eebdf70c; now 11.5 s and 27.6 s). In those old runs the first-call set-up
(k3_setup_s) was 97.9 s and 117.8 s (now ~4 s) and import_s 11.4 s (now 1.3-7 s). Step A tests whether a cold page
cache reproduces that. Step B, only if A says yes, re-times layout (a) at 1k, 10k, 100k for every code under one fixed
condition, so the README comparison is fair. Report only (never part of BC8, BC13, PW8 or a gate).

**Common.** Driver: main's /home/danliba/parcels-gpu/bench/case2.py (main at or after the commit of this brief).
Release files /home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz. JSON dir
/home/danliba/bench-runs/case2/json-warm; out-dirs /home/danliba/bench-runs/case2/warm/<code>_<N>_<tag>. Every code
reads the same inputs: the four files /home/danliba/data/derived/p0/forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_
{T,U,V,W}.nc and /home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc.
- "pre-read" = `dd if=<file> of=/dev/null bs=16M` for each of those five files plus the release file (one command each).
- "evict" = `dd if=<file> of=/dev/null bs=16M` for each of /home/danliba/data/raw/PSY4V3R1_mesh_hgr.nc, S_2013-10.nc,
  T_2013-10.nc, U_2013-10.nc and PSY4V3R1_mesh_zgr.nc (8 GB of other data, which pushes the inputs out of the 10 GB
  WSL page cache; read only, no sudo).
- Before and after every run: `free -m` (record buff/cache and available).
- Fork builds at eebdf70c via `--src-repo /home/danliba/bench-runs/gates-eebdf70c`, run with
  `env -C /home/danliba/bench-runs/gates-eebdf70c /home/danliba/bench-runs/gates-eebdf70c/orchestra/bin/run python
  /home/danliba/parcels-gpu/bench/case2.py run --src-repo /home/danliba/bench-runs/gates-eebdf70c --build <gpu|cpu> ...`;
  KELP and WY GPU (comparison): `--build kelp` / `--build wyatt` from /home/danliba/parcels-gpu with its
  orchestra/bin/run, as bench/README.md's case 2 section says. The workers take the locks; never wrap in lock.py.

**Step A (fork GPU, 100k, eebdf70c, `--split`).** A1: evict, then run (tag coldA1). A2: pre-read, then run (tag warmA2).
A3: evict, then run (tag coldA3). A4: pre-read, then run (tag warmA4). Record execute_s, k3_setup_s, import_s,
fieldset_s, the split buckets (field_load_transfer, other, compile, step_loop) and free -m. Verdict: data loading explains
the old slow runs if both cold runs have k3_setup_s >= 5x and execute_s >= 2x the warm runs. If the verdict is no,
STOP after Step A and report (the conductor asks the human).

**Step B (only if A says yes).** Condition "warm": pre-read immediately before every run. Codes: fork GPU (`--build gpu`),
fork CPU (`--build cpu`), KELP (`--build kelp`), WY GPU (comparison) (`--build wyatt`). Stock Parcels is not re-run (it
stops at 1k with R-007). Per N in (1,000, 10,000, 100,000), round 1 in the order gpu, cpu, kelp, wyatt, round 2 in the
reverse order (tags w1, w2). If a code's two execute_s differ by more than 10 %, run a third (tag w3) at the end of that N.
Expected execute: KELP ~380 / 400 / 950 s, WY ~250 s each, fork CPU <= ~400 s, fork GPU < 30 s.
Record per run: status, execute_s, wall_total_s, k3_setup_s / setup fields present, import_s, particle_steps (released
for the fork and WY; N x 2160 for KELP), ns per particle-step on the code's own basis, free -m before / after, peak RSS.
Table per N: median of the timed runs per code, and the speedups of the fork GPU over the other three (ratio of ns per
particle-step), with KELP's different basis noted.

**Timing window.** D-234: no timing run between 01:30 and 03:00 CET; check `date` before each run, and do not start one
that could reach 01:30 (stop and report). Memory: at most one run at a time; if `free -m` available < 6,000 MB before a
1M-class run (none here), stop.
**Files you may write.** Only under /home/danliba/bench-runs/case2/warm/ and json-warm/ (mkdir -p allowed). No repo file.
**Rules.** Read with the Read tool; ONE simple command per Bash call (no heredocs, pipes, `&&`, `;`, `cd`; use env -C);
run each month run in the background and wait for its notice; never kill processes; a refused command: stop and report;
no commit. **Attempt budget.** 2 per run. **Dependencies.** P5X-I1 merged (b4a87938); P5X-P1 done.
**Report.** Final message = section 8 report; saved by the conductor as orchestra/reports/P5X-P3-perf-runner.md.

**Addendum 1 (2026-12-13, conductor): Step A redone with a real cache drop.** Attempt 1 ran A1 (cold by "evict") and A2
(warm), then stopped. Streaming 8 GB of other data with dd did not evict the inputs (Linux keeps repeatedly read files on
its active list; U / V / W read back at 5-7 GB/s), so A1 was not cold: keep A1 / A2 as attempt-1 evidence only.
New "drop" (replaces "evict"): for each of the five input files and the release file, `dd if=<file> iflag=nocache count=0
status=none` (posix_fadvise DONTNEED on the whole file; no root). Check it worked before each cold run: drop; then
`dd if=<U file> of=/dev/null bs=16M count=4` and record the rate dd prints (cold = tens to a few hundred MB/s, cached =
GB/s); then drop U again. Step A anew: A1 drop, run (tag coldA1b); A2 pre-read, run (warmA2b); A3 drop, run (coldA3b);
A4 pre-read, run (warmA4b). Same records and the same verdict rule; also record fieldset_s and import_s. Step B is
unchanged (warm = pre-read before every run). Report each run's numbers as soon as all four Step A runs are done.

**Addendum 2 (2026-12-13, D-238, human approved): Step C, then Step B unconditionally.** Attempt 2's Step A verdict was
no. The human approved (a) a shared-JIT-cache test and (b) the fair re-timing. Run Step C, then Step B; Step B no
longer depends on Step A.
Step C (shared JIT cache, the P5-P4 method). Fork GPU, layout a, N = 100,000; each run from its own checkout with
that checkout's own driver and run wrapper (no --split, no --src-repo), and the main checkout's JIT cache as the old runs
had:
`env -C <S> NUMBA_CACHE_DIR=/home/danliba/parcels-gpu/.numba_cache <S>/orchestra/bin/run python <S>/bench/case2.py run
--build gpu --layout a --n 100000 --release-file /home/danliba/bench-runs/case2/release/release_layout_a_100000.npz
--out-dir /home/danliba/bench-runs/case2/shared/<tag> --json-dir /home/danliba/bench-runs/case2/json-shared --tag <tag>`
with S = /home/danliba/bench-runs/gates-4e8eb57e (B) or /home/danliba/bench-runs/gates-eebdf70c (H). Order and tags:
sharedC1 B, sharedC2 H, sharedC3 H, sharedC4 B, sharedC5 H. Pre-read before each. Record execute_s, k3_setup_s,
fieldset_s, import_s, jit fields present, the env NUMBA_CACHE_DIR in the JSON. Shows a cache clash if H after B (C2, C5)
and B after H (C4) are slow while H after H (C3) is fast. Report the pattern; no verdict rule.
Step B as written above (warm = pre-read before every run; gpu, cpu, kelp, wyatt; N = 1k, 10k, 100k; rounds w1 / w2 in
alternating order; w3 if the two differ by > 10 %). Pass `--tag` on every run and check that the JSON has the tagged name
(attempt 2 wrote untagged files); never overwrite an existing JSON.

**Addendum 3 (2026-12-13, human): Step D, fork CPU before vs after at 100k.** After Step B. Fork CPU (`--build cpu`),
layout a, N = 100,000, main's driver with `--src-repo <S>` (S = /home/danliba/bench-runs/gates-4e8eb57e for before (B),
/home/danliba/bench-runs/gates-eebdf70c for after (H)), invoked as in Step B. Alternate B1 H1 B2 H2 B3 H3 (tags cpuB1 ...
cpuH3), pre-read before each, json-dir /home/danliba/bench-runs/case2/json-warm, out-dir
/home/danliba/bench-runs/case2/warm/cpu_100000_<tag>. Record execute_s, ns per released particle-step, k3_setup_s,
fieldset_s, import_s, free -m. Report: per commit median, min, max; whether every H is slower than every B and whether
the median difference exceeds the within-commit spread (max minus min). No code reading (the conductor names the code
change if the difference is real).

**Addendum 4 (2026-12-13, human): Step D CANCELLED.** Do not run the fork CPU before-vs-after runs of addendum 3. Step B's fork CPU runs stay (README column). CPU performance work is on the after-project roadmap.
