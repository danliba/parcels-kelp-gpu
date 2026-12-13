# P5X-P1 — perf-runner — fork GPU case 2 at 10k and 100k: repeated runs with the per-part split (D-232 (a), D-235 (2), D-236)

Revised 2026-12-13 (D-236): 10k added; explicit per-part split with P5X-I1's `--split`; runs after P5X-I1 is merged.

**Goal.** The fork GPU's whole-run execute time, layout (a), grew from pre-tuning (4e8eb57e) to after tuning (eebdf70c):
10k 27.67 -> 108.86 s, 100k 79.28 -> 183.17 s, while the step-loop metric improved. Measure the spread with interleaved
repeats at both commits and record, per run and per execute call, the parts named by `--split` (PW5 tables, R-013 row
-> slot rebuild, field loading and transfer, compilation, step loop, output, call entry / exit, other), so the part that
grew can be named. Report only (never part of BC8, BC13, PW8 or a gate).

**Step 0 (smoke).** One 1-day run (`--days 1 --n 1000`, layout a, `--split`) per commit, B then H; check every bucket is
present (null only with a note), buckets + other = execute per call, and both commits are recorded. Stop and report if not.

**Runs.** Per N in (10,000, 100,000): 10 month runs with `--split`, alternating B / H (B1 H1 ... B5 H5), N = 10k first.
B = src of /home/danliba/bench-runs/gates-4e8eb57e (4e8eb57e), H = src of /home/danliba/bench-runs/gates-eebdf70c
(eebdf70c); the driver is main's bench/case2.py by absolute path, invoked exactly as P5X-I1's report says (the conductor
pastes it below before spawning). Release files /home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz;
out-dir /home/danliba/bench-runs/case2/rep/<N>/<B|H><i>; json-dir /home/danliba/bench-runs/case2/json-rep; tag
rep<B|H><i>. Then one `--profile` month run per (N, commit) (4 runs, tag prof<B|H>), separate from the timing runs.
The driver takes the machine and gpu locks itself; do NOT wrap it in lock.py. One run at a time, in the background;
wait for each completion notice.

**Record** per run: commits (fork, bench), status, execute_s, wall_total_s, setup_s, import_s, ns_per_particle_step_loop,
ns released, lock wait, peak RSS, device peak, the split totals and setup split; per execute call (day 1 .. 30): execute_s
and each bucket. Then per (N, commit): median / min / max of execute_s and of each bucket's total; the per-call shape
(does the growth sit in day 1, in every call, or grow with released particles?); which bucket(s) carry the B -> H
difference and the within-commit spread. From the profiles: the top categories and frames for B and H. Say plainly
what you can and cannot name from the data. Also state the per-call cost c (s per execute call) of any bucket that grew
at a roughly constant amount per call, and how it scales between 10k and 100k (the conductor turns that into the
production-season estimate).

**Timing window.** D-234: no timing runs between 01:30 and 03:00 CET. Before each run, check `date`; 10k and 100k month
runs take about 6-10 min wall; if a run could reach 01:30, stop and report.

**Files you may write.** Outputs under /home/danliba/bench-runs/case2/rep/ and json-rep/; your report text in the
final message (the conductor saves it as orchestra/reports/P5X-P1-perf-runner.md and writes any perf file).
**Rules.** Read files only with the Read tool; ONE simple command per Bash call (no heredocs, pipes, `&&`, `cd`; use
env -C where a working directory is needed); never kill processes; a refused command: stop and report; no commit.
**Attempt budget.** 2 per run. **Dependencies.** P5X-I1 merged into main.

**Invocation (from P5X-I1's report; filled in by the conductor before spawning).**

**Addendum (D-236, human 2026-12-13).** The season has ~223 daily execute calls (releases Oct-Jan ~123 days + 100-day drift, as in the G5.5 223-day run). State the per-call cost c so the conductor can compute c x 223 (and its dependence on N up to ~2.5M larvae).

**Invocation (filled 2026-12-13 from P5X-I1's report; main at b4a87938).** S = /home/danliba/bench-runs/gates-4e8eb57e (B)
or /home/danliba/bench-runs/gates-eebdf70c (H); the driver is main's /home/danliba/parcels-gpu/bench/case2.py:
`env -C <S> <S>/orchestra/bin/run python /home/danliba/parcels-gpu/bench/case2.py run --split --src-repo <S> --build gpu
--layout a --n <N> --release-file /home/danliba/bench-runs/case2/release/release_layout_a_<N>.npz --out-dir <O>
--json-dir /home/danliba/bench-runs/case2/json-rep --tag <tag>` (smoke: add `--days 1`, N = 1000, tag smoke<B|H>).
Profiled runs: the same with `--profile` in place of `--split` (never both: exit 2). Check in every JSON that
`worker.parcels_file` points into `<S>/src` and `fork_commit` is S's commit; stop and report if not. At B, buckets whose
functions do not exist in 4e8eb57e (e.g. pw5_tables: PW5 was merged after it) are null with a note: expected, not an
error. The worker takes the machine and gpu locks. You may create the out-dirs and json-rep with mkdir -p.
