# P5-P1 — perf-runner — re-check, G5.9 profile, cold-read pair, soak (v1.78 P5-P1; order per D-189)

**One commit (v1.78 P5-P1, D-189).** "The head after P5-B1 / P5-B2" = main **4e8eb57e**, fixed checkout
**/home/danliba/bench-runs/gates-4e8eb57e** (detached, clean). Baseline commit (BC8) = **425a16e1**, fixed checkout
/home/danliba/bench-runs/baseline-425a16e1. Main gets no src/ bench/ tests/ merge until part 3 (cold-read pair) is done.
Name the commit in every report section. G5.7 is not yet green (F-B, golden fixture pending the human); D-189
approved starting P5-P1 anyway.

**Read (Read tool, in the fixed checkout).** MERGE_SPEC v1.68 BC8, BC12, BC13; v1.71 DW1-DW4; v1.73 SK1-SK9; v1.76
PW1-PW3, PW8; v1.78 P5-P1 (grep "^| BC", "^| DW", "^| SK", "^| PW", "P5-P1 perf-runner"); tolerances.yaml P5.G5.2,
P5.G5.6, P5.G5.8, P5.G5.9; bench/README.md, `bench/case2.py run --help`; orchestra/perf/P5-G5.6-bench-case2.md (P5-P0's
probe section and format); DECISIONS D-167, D-169, D-175, D-189, D-190.

**Part 1 (P5-P1-1): the D-167 re-check (BC8, BC13 (1)-(5)).**
1. Gates record: the conductor's gates P5a and gates P5 results files at 4e8eb57e (named in the spawn prompt): write
   their P/FAIL lines; G5.7 FAIL by F-B skips only is expected (D-189). Any other P FAIL: STOP and report.
2. BC13 (2) environment block (BR4) for B and C, from a first probe JSON of each; if any field differs (GPU, driver,
   CUDA, WSL memory, power mode, package versions): the re-check is VOID (D-169 (7) (d)): STOP and report (the head
   repeats need their own precheck and brief).
3. Probes: layout (a), `--probe`, N = 100,000, 1,000,000, 2,000,000 (release files under
   /home/danliba/bench-runs/case2/release/, check names with `ls`); per N, 5 repeats each, interleaved B C B C B C B C
   B C, each a new process: `orchestra/bin/run python bench/case2.py run --build gpu --layout a --n <N> --probe
   --release-file <file> --out-dir /home/danliba/bench-runs/case2/recheck/<B|C>_a_<N>_r<k> --json-dir
   /home/danliba/bench-runs/case2/json-recheck --tag <B|C>_r<k>`, run FROM the fixed checkout of that build (cd there
   in the same Bash call is not allowed: use the checkout's absolute path for orchestra/bin/run and bench/case2.py).
   Report GPU clocks / temperature before each repeat (from the JSON). One run at a time; the driver takes the locks.
4. Figures (BC13 (4)-(5)): per N median ns / particle-step of B and C, ν = (max − min) / median of B (at least 0.02).
   Band per N: median_B · (1 − ν) ≤ median_C ≤ median_B · (1 + ν). All three in band: "early baseline stands"; B's
   medians are the baseline's probe figures (OPEN-103 (a)); add the ratio of each P5-P0 probe median to the re-check's
   B median at the same N (read by no rule). Any N out of band: STOP and report (head repeats, separate precheck).
5. Append a section "BC8 re-check (P5-P1-1)" to orchestra/perf/P5-G5.6-bench-case2.md and key `bc8_recheck` to the
   .json (pair table: per N, B and C repeat values, medians, ν, band verdict). Hand back.

**Part 2 (P5-P1-2): G5.9 profile (PW1)** — after the conductor merges/approves the profile tool (P5-I2); its own
spawn prompt gives the tool path. Nsight Compute and nvdisasm are NOT installed (checked 2026-12-04): state it;
controlled timing + PTX fallback (OPEN-104 (c) (i)); (ii) "not measured: ncu not installed".
**Part 3 (P5-P1-3): cold-read pair (DW2 (2))** — BC12 precheck; warm 2M layout (a) month at C (BC10 dumps), then the
same with `--cold-read`; DW2 (4)-(5) and test idea (ii) (day-30 dumps bitwise per id); G5.2 report.
**Part 4 (P5-P1-4): soak G5.8** — after the OPEN-109 test change merges (D-189, D-190); SK9 precheck first.

**Rules.** No code, no scripts written. Python only via orchestra/bin/run. Read files with the Read tool; Bash only for
commands that run something (no cat / sed / grep / ls on repo paths; `ls` on /home/danliba/bench-runs is fine). One
command per Bash call, no pipes or chaining; long runs in the background, wait for the completion notice. Never kill
processes. A refused command: do not rephrase or split it; stop and report it. Do not commit.
**Files you may write.** orchestra/perf/P5-G5.6-bench-case2.md / .json (append), orchestra/perf/P5-G5.9-profile.md /
.json, orchestra/perf/P5-G5.2-*.md, orchestra/perf/P5-G5.8-soak.md; outputs under /home/danliba/bench-runs/case2/.
**Attempt budget.** 2 per part. **Report.** Final message per part = section 8 report; the conductor saves it as
orchestra/reports/P5-P1-<part>-perf-runner.md.

**Addendum (conductor, 2026-12-05, after a deadlock).** NEVER wrap bench/case2.py, bench/profile_g59.py or
bench/soak.py in orchestra/bin/lock.py: each driver takes the machine (exclusive) and gpu locks itself; an outer lock
deadlocks it (P5-P1-1's first probe hung 8 h this way). Call the driver directly with the checkout's
orchestra/bin/run. If a run shows no progress for 2× its expected time, report it; never kill anything.

**Locking rule (conductor, 2026-12-05; overrides .claude/agents/perf-runner.md line 16 for these drivers).** Do NOT
wrap bench/case2.py, bench/profile_g59.py or bench/soak.py in orchestra/bin/lock.py (machine or gpu): each driver
takes the machine (exclusive) and gpu locks itself, and an outer lock deadlocks it. Call the driver directly with the
checkout's own run wrapper and driver path. Only commands that are not these drivers get the definition's lock wrapper.
