# P5-O1b2 — oracle-keeper (sonnet, medium) — finalize fixture F-B (resume of P5-O1b run 2)

**Status.** The human removed the immutable flag from ~/data/golden/p5 (D-203); cpu_wrap/ and gpu_ref/ inside it stay
immutable (do not touch them). Everything else from orchestra/briefs/P5-O1b-oracle-keeper-fb.md and its Addendum 1
holds (fork-built parity reference, written exception, common-mode paragraph). Run 2 stopped only at `OUT.mkdir`.
**Goal.** Finish F-B in ~/data/golden/p5/cpu_boundary/ WITHOUT re-running the release draw or the CPU run:
1. Check the scratch inputs are the ones run 2 produced (sha256): /home/danliba/oracle-scratch/p5o1b/
   release_layout_c_100000.npz 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2,
   traj.parquet 20f40d67f699ca4d814cdbaf11cbfd803e8e823a6ded399582bcd700c92c4bbf,
   final_state.npz 0d1e52f5f044bad65d9635169617a19b66e762baa21c0e5c0e90a2553893e448; checks/release.json and
   checks/run.json present. Any mismatch: stop and report.
2. Your script oracle/p5_cpu_boundary.py (untracked in main, sha256 7f172113ccfd724052274e27ac9f93a7144de46bc9059f3b3cd1e819fa25e241,
   unchanged since run 2) runs the finalize part. Its finalize imports numba / pandas / pyarrow / xarray, so run it as
   `orchestra/bin/run python oracle/p5_cpu_boundary.py --part finalize` from /home/danliba/parcels-gpu (not bare
   python3). If you need to change the script (e.g. the recorded finalize command string must match the command you
   actually ran), rewrite it with Write and say so in the report; PROVENANCE then records the final script sha256.
3. Write PROVENANCE.md in cpu_boundary/ with the common-mode paragraph required by Addendum 1 (what is shared: the
   fork's convert_mesh in sampler, run and counts; why G5.7 cannot see a convert_mesh fault; R-001 / G0.5b). Also note
   the two independent checks the human ordered (D-187): P5-O1c band mask = fork band (5328 starts, commit 5d6a72bd)
   and P5-O1d stock-KELP boundary run = F-B exactly (see orchestra/reports/P5-O1c-*.md, P5-O1d-*.md).
   cpu_boundary/ then holds exactly: release_layout_c_100000.npz, traj.parquet, final_state.npz, PROVENANCE.json,
   PROVENANCE.md.
4. All self-checks in PROVENANCE `self_checks` must be ok (finalize exits 2 otherwise: stop and report).
5. `python3 -I orchestra/bin/verify_manifests.py freeze golden`, then `python3 -I orchestra/bin/verify_manifests.py check`.
   Expected: no golden mismatch. The test-engineer (P5-T4j) re-freezes the tests manifest in parallel; if the check
   still lists the three tests-manifest contract files, report that verbatim and do not act on it.
6. Do NOT chattr anything, do NOT run tests, do NOT commit (the conductor commits oracle/p5_cpu_boundary.py and
   tests/golden/MANIFEST.sha256).
Commands plain, one per Bash call, no pipes or chaining; files written with Write only. A refused command: do not
rephrase or split it; stop and report. Never kill processes, never delete scratch.
**Files to read.** orchestra/briefs/P5-O1b-oracle-keeper-fb.md (incl. Addendum 1); orchestra/reports/P5-O1b-oracle-keeper.md;
oracle/p5_cpu_boundary.py; ~/data/golden/p5/cpu_wrap/PROVENANCE.json (pattern); the P5-O1c / P5-O1d reports.
**Files you may write.** ~/data/golden/p5/cpu_boundary/** (new); oracle/p5_cpu_boundary.py (only if needed, step 2);
tests/golden/MANIFEST.sha256 via freeze only.
**Contract sections.** MERGE_SPEC v1.78 F-B row and "F-B layout"; v1.68 BC4, BC5, BC9, BC11; v1.75 GB8.
**Tests that must pass.** all F-B self-checks; verify_manifests check: no golden mismatch.
**Attempt budget.** 2 finalize runs with distinct failures. **Dependencies.** P5-O1b run 2 (scratch), D-203 unlock.
**Out of scope.** CPU rerun, src/, tests/, bench/, contracts, GPU, chattr, approval.
**Report.** Final message = section 8 report (files with bytes and sha256, bc9_counts, self-checks, script sha256,
freeze / check output). Saved by the conductor appended to orchestra/reports/P5-O1b-oracle-keeper.md.
