# P6-O4b — oracle-keeper: build F-OFF r2 with the D-276 Q1 starting set (staging, NOT golden)

Read orchestra/briefs/_phase6.md first (rules, guard rule, the D-267 and D-273 M5 exceptions). EVERY Python command goes
through the worktree's orchestra/bin/run (or run-oracle): never plain python3, never `sed -i`, no heredoc scripts (write
files with Write / Edit).

## Goal
Build F-OFF r2, CPU and GPU, into the existing empty staging folder `~/data/staging/p6/biology_off_r2/`. The human
answered P6-O4's question with (a) + (b) (D-276 Q1). The contract is now MERGE_SPEC v1.97 (main b823e362, P6-T1g):
- the starting set is VG5a (c) groups (1)-(4);
- the self-checks are VG5a (d);
- the release.npz / PROVENANCE.json layout is VG5a (f).

Follow VG5a (c), (d) and (f) literally. The layout is the contract between you and the G6.10 test, so use exactly
those field names and dtypes.
- New detached worktree: `git worktree add --detach ~/bench-runs/p6-o4b/wt b823e362`. Leave ~/bench-runs/p6-o4/ as it
  is. Nothing is deleted. The src/ code is the same as 882cb7fd (only docstrings changed since).
- Group (3), coastal-adjacent: your P6-O4 design (oracle/p6/p6_off_r2_design.py), with no run-based selection.
- Group (4), dry-ring starts: as VG5a (c)(4) says. Aim for 100; at least 50 are required. Report the count.
- Configuration unchanged from P6-O2b / P6-O4:
  - no [biology];
  - Wc = continuity + fixw;
  - 72 steps of 1200 s;
  - output every 4 h;
  - checkpoint at 36 + resume in a new process;
  - two runs per device.
- Ring counts: CPU find_elements on the dumped lon / lat, never soa__elem.
- Self-checks: VG5a (d) plus the P6-O2b ones (resume == straight bitwise; reruns bit-identical; launched kernels as
  BS14 (2): _kelp_step_kernel, _w_record_kernel, _soa_scatter_kernel, no hooked / biology kernel; every live particle
  checked; FREE slots excluded).
- PROVENANCE.json (the VG5a (f) fields) + PROVENANCE.md. Include the commit, the starting set by id range and design
  rule (the "document the F-OFF starting set" of D-273 M7), the sha256 and size of every file, wall / RSS, and kernel
  names and counts.
- Run the GPU parts under the gpu lock (`python3 -I orchestra/bin/lock.py gpu -- ...`) and the heavy parts under the
  machine lock. Another agent may hold a lock: wait, kill nothing.

## Files to read
- MERGE_SPEC.md VG5a and BS14 (search "| VG5a", "| BS14").
- tolerances.yaml P6 biology_off_identity (Read / grep / sed -n).
- orchestra/reports/P6-O4-oracle-keeper.md.
- oracle/p6/p6_off_r2_design.py, p6_off_run.py, p6_off_check.py.
- oracle/fixture_kelp_edge.py (read only).

## Files you may write
- oracle/p6/p6_off_r2_*.py (new files; you may also edit p6_off_r2_design.py, which is yours).
- ~/data/staging/p6/biology_off_r2/.
- ~/bench-runs/p6-o4b/ (worktree, scratch).

## Tests / budget / dependencies / out of scope
- Every self-check must PASS. On a failure, stop and report it, classified. Never edit a check to make it pass.
- Budget: 3 runs per part.
- Dependencies: main b823e362 (v1.97).
- Out of scope: golden (the move comes after the conductor's review), manifests, freezing, tests, F-T, any contract
  question (stop and report instead).

## Report path
Final message; the conductor saves it as orchestra/reports/P6-O4-oracle-keeper.md (appended as P6-O4b). It contains:
- files, sizes, sha256;
- wall / RSS;
- the starting set (design and counts per group);
- the final status counts;
- each self-check with its result;
- any guard exceptions used.
