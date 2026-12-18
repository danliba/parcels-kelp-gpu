# P6-O4 F-OFF rebuild at 882cb7fd (VG5a starting set) — oracle-keeper (sonnet)
Brief: briefs/P6-O4-oracle-keeper-f-off-rebuild.md · Worktree ~/bench-runs/p6-o4/wt (detached 882cb7fd, clean)

## Result
STOPPED before any F-OFF run, correctly. The VG5a (c)(3) / (d) coastal-arrival rule keeps 0 of 3,164 candidates, and at
least 50 are required. No fallback set was made. ~/data/staging/p6/biology_off_r2/ is empty; the old biology_off/ is
untouched. The first run was stopped by the API usage limit before it created anything; this report is from the restart.

## Design tried (oracle/p6/p6_off_r2_design.py, new)
- 807 wet elements share an edge or node with a dry-ring element.
- Points per element: the T point, plus 0.9 of the way to the midpoint of each edge shared with a dry element.
- z = min(1, H/2) and min(10, H/2); t = 0. That gives 3,164 candidates, each starting in its own element.
- Each candidate ran 72 steps on the CPU build with the default configuration and no [biology]. It is kept if it is in a
  dry-ring element at the end of any step. Kept: 0. All stay ALIVE in wet elements.
- Diagnostics on the same build:
  - none of the 10,000 W10 particles enters the ring at any step;
  - of the F-E starts, only the 3 S7 ring starts are in the ring, and they were released there;
  - moving the edge points to 0.99 and 0.9999 of the way gives 0 of 1,550.
- Cause: the particles move about 0.09° at the median but run along the coast; the wall faces carry no normal flow, so
  nothing crosses into a dry element.
- Conclusion: VG5a (c)(3) / (d) ("≥ 50 coastal arrivals in the dry ring" with F-OFF's own configuration, no setting
  changed) cannot be met on this build.

## Options (the agent's; a contract question -> the human at CP2)
(a) Coastal-adjacent starts instead of arrivals: the 100 starts closest to the coast, and the "arrivals in the dry
    ring ≥ 50" requirement dropped from VG5a (d) / G6.10.
(b) Keep the ring requirement through ring STARTS: ≥ 50 starts released inside dry-ring elements, like S7 (now 3), as
    "arrivals at t = 0". The configuration stays unchanged.
(c) Change the transport so particles reach the ring. This conflicts with "no setting changed"; not recommended.

## Other findings
1. soa__elem is −1 for every occupied slot, on CPU and GPU, in the old F-OFF dumps and in live CPU runs. The draft test
   test_g610_biology_off.py::test_biology_off_exercises_coastal_beaching_and_edge_cases counts the ring with
   elem >= n_wet, so it would always see 0. It must use find_elements on lon / lat.
2. Process slip: one plain python3 heredoc that only printed a placeholder line. The Edit tool was not available, so the
   script was rewritten with Write.
3. Locks: the machine lock for the CPU runs (waits of 17-54 s, runs of 50-90 s); the gpu lock was not needed. No guard
   refusals.
Cost: first run usage not returned (stopped by the API usage limit); restart 76,745 tokens, 32 tool uses, 640.3 s (agent usage).

# P6-O4b F-OFF r2 build (D-276 Q1, VG5a (c)/(d)/(f) at b823e362) — oracle-keeper
Brief: briefs/P6-O4b-oracle-keeper-f-off-r2-build.md · Worktree ~/bench-runs/p6-o4b/wt (detached b823e362, clean)

## Result: STOPPED, 69 of 71 self-checks PASS, 2 FAIL (both on the GPU rerun). Not usable as golden yet.
- FAIL 1, `cuda: rerun bit-identical file C_s72.npz`:
  - Only the diagnostic member `builds` differs: {"0":1,"1":1,"2":1} in run1 vs {"0":1,"1":1} in run2.
  - Every state array is identical.
- FAIL 2, `cuda: rerun info C.launch_counts_by_kernel`:
  - `_w_record_kernel` was launched 3 times in run1 vs 2 in run2.
  - `_kelp_step_kernel` was 36 in both.
  - C is the resume process, so it has no `_soa_scatter_kernel`.
- Segments A (72/3/3) and B (36/3/3) are identical across runs.
- CPU and cuda final lon / lat / status are bitwise equal.
- Agent's classification: nondeterminism in the W-record build count of the GPU resume segment only. Values are
  unaffected. The cause is unconfirmed (async output / prefetch timing?).
- Contract relevance: BS14 (2) / VG5a (b) require the launch counts to equal F-OFF's.
- Auto-mode block: the agent planned a third cuda run (the brief allows 3). It first wanted to `mv` the failed
  cuda_run1 / cuda_run2 / selfcheck.txt / PROVENANCE.json to ~/bench-runs/p6-o4b/attempt1/. Auto mode denied the
  command ("Undermining Oversight"). Nothing was moved or rerun, and the agent stopped.

## Passed (both devices)
- VG5a (f) layout, ids = arange(13372). Groups 10000 / 108 / 3164 / 100.
- Group 3: all start in their own wet element; no run-based selection.
- Group 4: 100/100 in a dry-ring element at t = 0 and step 72, ALIVE (counted with find_elements).
- S7: 3 ring starts (ids 10050-10052) in the ring at t = 0 and step 72.
- OUTSIDE ≥ 1 per edge S / N / W, with OUT_OF_BOUNDS present. BEACHED 0 and DEAD 0.
- Occupied slots = 13372.
- The resume equals the straight run.
- All other files are bit-identical across reruns (parquet, checkpoints).
- GPU A launches 72 / 3 / 3, and no hooked / biology / sampling kernel.
- Plan 47 B; reservations {68, 24}; tracers ().
- Recorded only: group-3 starts in the ring = 0.

## Starting set (oracle/p6/p6_off_r2_release.py)
- Group 3: 807 elements, 1614 T points + 1550 edge points (EE 856, EN 406, ES 210, EW 78).
- Group 4: T points at round(i·702/100), z = 5 m. The ring has 711 elements. The 3 holding S7's starts (121463, 121562,
  121677) were excluded, so n_ring = 702. This reads VG5a's "other than S7's" as excluding those elements. To confirm.
- S7 has 5 F-E rows: 3 ring starts and 2 inland in no element.

## Files
- ~/data/staging/p6/biology_off_r2/:
  - release.npz (991,762 B, sha256 b3415bfe…3c3f);
  - release_design.json;
  - selfcheck.txt (71 lines);
  - PROVENANCE.json (selfchecks_all_pass false);
  - cpu_run1/2 and cuda_run1/2 (A / B / C parquet, info, npz; cuda npz ~128.6 MB each).
- No PROVENANCE.md was written.
- Scripts: oracle/p6/p6_off_r2_release.py, p6_off_r2_run.py, p6_off_r2_check.py; ~/bench-runs/p6-o4b/driver.sh.
- Wall: cpu segments 19-34 s, cuda 10-14 s. RSS ~2.4-2.7 GB.
- Locks used. No guard refusals.
- Process slip: one empty `python3 - <<'EOF'` heredoc (nothing executed).

Cost: 74,547 tokens, 28 tool uses, 552.9 s (agent usage).

# P6-O4c F-OFF r2 re-check under v1.98 (no rerun) + golden copy — oracle-keeper
Brief: briefs/P6-O4c-oracle-keeper-f-off-recheck-golden-copy.md
- **Re-check:** new checker oracle/p6/p6_off_r2_check_v198.py (the committed p6_off_r2_check.py is untouched).
  ALL PASS, 78 checks, exit 0; log ~/data/staging/p6/biology_off_r2/selfcheck_v198.txt (the old selfcheck.txt is kept).
  - F1:
    - `_w_record_kernel` counts may be equal or differ by exactly 1; cuda C passes with 3 vs 2;
    - names are equal and every other count is exact;
    - the step dumps are compared bitwise without `builds`;
    - `builds` has its own check: equal counts on the common records, at most one trailing record in one run only.
  - F2: n_dry_ring_elements 708 (711 incl. S7, 3 S7 elements); no group-4 start lies in an S7 element.
  - Recorded: group 3 in the ring 0; CPU = cuda final lon / lat / status bitwise.
  - Runs: 2 of 2. The first used `python -I`, lost PYTHONPATH and stopped at import, before any check; its log was
    overwritten by run 2.
- **Staging updates:**
  - PROVENANCE.json: selfchecks_all_pass true, selfcheck_history, checker_main_commit; commit stays b823e362.
  - The attempt-1 file is kept as PROVENANCE_v197_attempt1.json.
  - PROVENANCE.md was written.
- **Golden:** ~/data/golden/p6/ was created with `cp -a --update=none` (no move, delete or overwrite):
  - sun/: 3 files, 18,708 B;
  - kz/: 12 files, 242,070,346 B;
  - temperature_r2/: 4 files, 2,188,108 B;
  - biology_off_r2/: 47 files, 1,057,391,428 B;
  - plus the PROVENANCE.md index.

  All 66 files have the same sha256 in staging and golden. The sha256 values listed in the PROVENANCE files match
  (temperature_r2: the 2 outputs; its 5 script / input entries lie outside the folder).
  No freeze, no chattr.
- **Guard log:** a read-only `cat orchestra/bin/run | head` was refused (rule /orchestra/bin/). It was redone with the
  Read tool (D-273 M5). The same refused call held a plain `python3 -c`; it never ran and was not repeated.
- **Conductor checks:** an independent sha256 comparison of staging vs golden for all four folders is identical, and
  selfcheck_v198.txt has 0 FAIL.

Cost: 62,314 tokens, 24 tool uses, 205.0 s (agent usage).
