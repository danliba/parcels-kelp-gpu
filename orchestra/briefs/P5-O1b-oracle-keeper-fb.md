# P5-O1b — oracle-keeper (sonnet, medium) — fixture F-B (layout (c) boundary parity reference for G5.7)

**Status: READY after P5-V1 ends** (one heavy run at a time). D-180 D: build F-B if its self-checks pass; it stays
UNLOCKED and UNAPPROVED (no `chattr +i`, no approval line) until the human approves it.

**Goal.** Build ~/data/golden/p5/cpu_boundary/ exactly as MERGE_SPEC v1.78 "F-B layout" fixes it
(orchestra/contracts/MERGE_SPEC.md, grep "F-B layout", ~l. 3727-3768; F-B row ~l. 3724; BC9 ~l. 3464; BC11 ~l. 3466;
P5.G5.7 reference_content ~l. 3477; P5-O1b task text ~l. 3948):
1. Release file `release_layout_c_100000.npz`: bench/release_case2.py `draw_case2_starts("c", 100000, seed=20131001)`
   on the Peru mesh, from MAIN (/home/danliba/parcels-gpu, head after P5-P0; bench/release_case2.py last changed at
   d4bdb470305dac086bb119f45c11474134b80036 — record the commit you actually use with
   `git log -1 --format=%H -- bench/release_case2.py`), run through /home/danliba/parcels-gpu/orchestra/bin/run.
   Keys lon, lat, z, release_t (all 0.0) float64, id order. A new script oracle/p5_cpu_boundary.py may call it.
2. CPU run at tag gate-P4 (commit 667b2634d98b3a54098a2cff623b831db6b72f9b) in the existing worktree
   /home/danliba/bench-runs/p5o1/wt-gate-P4 (do not remove; do not patch its code): the 100,000 starts released at
   t = 0, 10 days on M31 records 0-10, stop mode, dt 1200 s, continuity + residual, outputs every 14,400 s
   (traj.parquet, 61 times), final kelp_state at t = 864,000 s -> final_state.npz with F-W's keys. Set the run up as
   oracle/p5_cpu_wrap.py does for F-W (same helpers, same assertion that parcels.__file__ lies under the worktree's src/).
3. PROVENANCE.json with keys code / sampler / release_file / run_config / inputs / files / bc9_counts exactly as the
   layout states (`code` holds only the fork build; bc9_counts by GB8's NEMO rules with gate-P4's bound functions,
   method text says so). PROVENANCE.md optional. No other files in the directory.
4. Self-checks (record each in PROVENANCE `self_checks`): code_pairs sum to 100,000; OUTSIDE pairs sum to
   sum(open_edge_exit) + outside_other; traj.parquet has 61 output times 0 … 864,000 s; release file sha256 equals
   `release_file.sha256`; final_state particle_id = 0 … 99,999 ascending; a second draw of the release file is
   identical (sha256).
5. Freeze: `python3 -I orchestra/bin/verify_manifests.py freeze golden` (main checkout), then `... check` (must report
   manifests OK). Do not run any tests (G5.7 is run later by P5-B2 / the gate). Do NOT `chattr +i` anything.

**Memory and machine (D-107).** CPU run: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine
--exclusive -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G <run> python ...`, foreground.
Exit 137 = cap hit: stop and report; do not raise the cap. Commands plain, one per Bash call, no pipes or chaining;
scripts written with Write only. Never kill processes. A refused command: do not rephrase or split it; stop and report.

**Files to read.** orchestra/briefs/_common.md; orchestra/briefs/P5-O1-oracle-keeper-month-fw-fg.md and
orchestra/reports/P5-O1-oracle-keeper.md (precedent); oracle/p5_cpu_wrap.py, oracle/p4_common.py,
oracle/golden_provenance.py; ~/data/golden/p5/cpu_wrap/PROVENANCE.json; bench/release_case2.py;
tests/contract/stream/_boundarylib.py and test_g57_boundary_parity.py (read only: what the loader expects).
**Files you may write.** oracle/p5_cpu_boundary.py (new); ~/data/golden/p5/cpu_boundary/** (new files only);
tests/golden/MANIFEST.sha256 (via freeze only); scratch /home/danliba/oracle-scratch/p5o1b/.
**Contract sections.** v1.78 F-B row and "F-B layout"; v1.68 BC4, BC5, BC9, BC11; v1.75 GB8; P5.G5.7 reference_content.
**Tests that must pass.** Every self-check above; `verify_manifests.py check` = manifests OK after the freeze.
**Attempt budget.** 2 full builds with distinct failures, then stop and report.
**Dependencies.** P5-I1 merged (425a16e1, sampler); tag gate-P4; F-W (P5-O1) as the pattern.
**Out of scope.** src/, tests/, bench/, contracts; GPU runs; chattr; approval; removing worktrees or files.
**Report.** Final message = section 8 report (files with bytes and sha256, PROVENANCE bc9_counts, self-checks, run
time, peak memory if measured). Saved by the conductor as orchestra/reports/P5-O1b-oracle-keeper.md. Commit
oracle/p5_cpu_boundary.py and the MANIFEST in main with a plain `git commit` of those paths only.

## Addendum 1 (conductor, 2026-12-04) — written exception: F-B is a fork-built reference
Run 1 stopped (correctly, per the role rule) on the common-mode risk: the sampler, the gate-P4 CPU run and the BC9
counts all use the fork's convert_mesh, shared with the GPU build G5.7 compares. Conductor answer:
- F-B is by contract a FORK-BUILT parity reference, not an independent oracle: MERGE_SPEC v1.78 F-B row ("CPU build at
  tag gate-P4"), "F-B layout" (sampler = bench/release_case2.py; bc9_counts with gate-P4's convert_mesh /
  build_step_mesh / find_elements), contract v1 approved by the human (D-162), F-B build ordered by the human (D-180 D).
  G5.7 tests GPU vs CPU parity of the same fork; mesh-adapter correctness is covered elsewhere (R-001, G0.5b vs Fix_W).
  Same pattern as F-C (P4-T2) and F-W / F-G (P5-O1), built with a gate tag's orchestra/bin/run.
- Exception granted for this task only: steps 1-3 run the fork code through orchestra/bin/run (main for the sampler,
  the gate-P4 worktree's for the run and the counts), exactly as the brief says. Record the common-mode risk in
  PROVENANCE.md (one paragraph: what is shared, why G5.7 cannot see a convert_mesh fault, R-001 / G0.5b) and in the report.
- Your proposed independent checks (numpy band mask; stock-KELP boundary run) are NOT part of this task; the conductor
  takes them to the human as an optional report-only item.
