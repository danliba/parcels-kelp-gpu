# P4-T2 — oracle-keeper (sonnet, medium) — Phase 4 fixtures F-C (cpu_ref) and F-R (kelp_rng)

**Goal.** Produce ~/data/golden/p4/cpu_ref/ (F-C, parts (1)-(8)) and ~/data/golden/p4/kelp_rng/ (F-R) exactly as
MERGE_SPEC v1.65 specifies: files, dtypes, units, self-checks, and PROVENANCE.json listing:
- inputs with sha256;
- the producing script with its sha256;
- code versions;
- run config;
- the self-check results.
Then freeze the golden manifest. Order: F-R first (small, oracle env), then F-C.
If a self-check fails, STOP and report. Do not change the design and do not fake a case. In particular:
- F-C self-check (1): per_step at gate-P2 must equal gate-P3 bitwise, else stop (CR1);
- self-check (2): within P2.G2.1 per_step 1e-6 m with codes exact, and trajectory_main vs the p0 KELP golden;
- self-check (3): determinism of a second run;
- self-check (4): counts.

**Worktrees (created by the conductor; do not remove them):**
- /home/danliba/bench-runs/p4t2/wt-gate-P3 (tag gate-P3, 5c5e1da4);
- /home/danliba/bench-runs/p4t2/wt-gate-P2 (tag gate-P2, 09fdff29).
F-C runs as the contract says: cd into the worktree, then
`orchestra/bin/run python /home/danliba/parcels-gpu/oracle/p4_cpu_reference.py ...`. The worktree's orchestra/bin/run
puts that worktree's src/ first; the script checks that `parcels.__file__` lies under it. Part (1) runs at both tags;
parts (2)-(8) at gate-P3. F-R runs through `orchestra/bin/run-oracle` (KELP 1.1.0 e72e3b76; the functions are at
E/kelp/numerics/diffusion.py:194, 219, 234).

**Memory and machine (D-107; host 10 GB RAM + 8 GiB swap; kelpstep-sized runs peak ~8.2-8.5 GB):**
- Every F-C run that loads the Peru mesh or runs `execute` uses
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python ...`
  (MP5 plus the D-107 cap).
- Exit 137 means the cap was hit: stop and report. Do not raise the cap.
- One heavy run at a time, in the foreground.
- A test-engineer task (P4-T3) runs in parallel. Its check.py runs queue behind your exclusive lock; that is intended.

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md;
- MERGE_SPEC.md v1.65 (grep "### v1.65") and the rows it cites:
  - v1.52 RG2, OPEN-63 (a), CR1, CK13 (i), SL8, DS2, RT3, FK4, BH5;
  - P2.G2.1 per_step / trajectory_main in tolerances.yaml;
  - P3.G3.2b edge_counts_execute;
- oracle/p2_common.py, oracle/p3_common.py, oracle/golden_provenance.py, oracle/fixture_kelp_step.py (F-P),
  oracle/fixture_kelp_edge.py (F-E), oracle/p3_kelp_multistep.py (precedent);
- PROVENANCE.json format of ~/data/golden/p2/kelp_step and ~/data/golden/p3/*;
- the F-S fixture named in v1.65 (6).

**Files you may write.**
- /home/danliba/parcels-gpu/oracle/p4_cpu_reference.py and oracle/p4_kelp_rng.py (new; shared helpers may go in a new
  oracle/p4_common.py);
- ~/data/golden/p4/** (new files only);
- /home/danliba/parcels-gpu/tests/golden/MANIFEST.sha256 (via `verify_manifests.py freeze golden`);
- scratch in /home/danliba/oracle-scratch/p4/ or /home/danliba/bench-runs/p4t2/ (not inside the worktrees' tracked
  files).

**Contract sections.** v1.65 F-C, F-R; v1.37 MP5; D-010 / D-043 (test data: the conductor's sanity check approves).
**Tests that must pass.**
- every v1.65 self-check, recorded in PROVENANCE;
- `python3 -I orchestra/bin/verify_manifests.py check` clean after your golden freeze.
Report the total size; if it exceeds 1 GB, stop and ask first.
**Attempt budget.** 2 full builds per fixture with distinct failures, then stop and report.
**Dependencies.** Phase 4 contract committed (24951c37); main at bd186d41 (no fork code needed: F-C uses the tagged
worktrees).
**Out of scope.** tests/, src/, contract changes (report questions; the conductor decides test-data-only details,
D-010); removing worktrees or files.

**Report.** Final message (ORCHESTRA section 8 template; the conductor saves orchestra/reports/P4-T2-oracle-keeper.md):
- every file with size and sha256;
- each self-check result with numbers (per_step max diffs at gate-P2 vs gate-P3, vs F-P; trajectory vs p0 golden;
  determinism);
- run times and peak RSS of each heavy run;
- the golden freeze output;
- open questions.
