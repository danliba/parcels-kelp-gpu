# P6-O4 — oracle-keeper: rebuild F-OFF at the final-OK commit with the VG5a starting set (staging, NOT golden)

Read orchestra/briefs/_phase6.md first (rules, guard rule, exceptions). EVERY Python command goes through the worktree's
orchestra/bin/run (or run-oracle): never plain python3, never `sed -i` (edit files with Write / Edit).

## Goal
The approved contract (main 882cb7fd: MERGE_SPEC v1.96, D-273 M7, D-274) says F-OFF is rebuilt, CPU and GPU, at the commit
of the final OK, before the first BUILD merge, with the starting set of VG5a (c)-(e). Build it into a NEW staging folder
`~/data/staging/p6/biology_off_r2/` (leave `biology_off/` as it is; nothing is deleted), from a NEW detached worktree
`git worktree add --detach ~/bench-runs/p6-o4/wt 882cb7fd`, using that worktree's orchestra/bin/run.
- Reuse your P6-O2b driver and checker (oracle/p6/p6_off_run.py, p6_off_check.py): copy them into new files
  (p6_off_r2_run.py, p6_off_r2_check.py); do not edit the committed ones.
- Starting set per VG5a: W10 10k (ids 0-9999); the 108 F-E starts (10000-10107: S7 coastal / dry ring, S8 rule-4 wall,
  S2 / S3 edge-of-domain exits, S5, S6, S9, S10); NEW 50-100 coastal-arrival starts (ids from 10108; design them so they
  reach the coast within the 72 steps; record the design). Same configuration as before: no [biology], Wc = continuity +
  fixw, 72 steps of 1200 s, output every 4 h, checkpoint at 36 + resume (new process), two runs per device.
- Self-checks: VG5a's (occupied slots only, FREE excluded, EVERY live particle checked; launched kernels as BS14 (2):
  _kelp_step_kernel, _w_record_kernel, _soa_scatter_kernel and no hooked / biology kernel; slots in the dry ring counted;
  at least one OUTSIDE per open edge; BEACHED and DEAD counts 0), plus the P6-O2b ones (resume == straight bitwise; reruns
  bit-identical; statuses).
- PROVENANCE.json + PROVENANCE.md: commit 882cb7fd, the starting set by id range and design rule (this is the
  "document the F-OFF starting set" of D-273 M7), sha256 of every file, sizes, wall / RSS, kernel names and counts.
GPU parts under the gpu lock (python3 -I orchestra/bin/lock.py gpu -- ...), heavy parts under the machine lock; another
agent may be holding the gpu lock for short stub checks: wait, kill nothing.

## Files to read
MERGE_SPEC.md (main) BS14, VG5a (search "| VG5a", "| BS14"); tolerances.yaml P6 biology_off_identity (Read / grep / sed -n);
orchestra/reports/P6-O2-oracle-keeper.md (F-OFF part); oracle/p6/p6_off_run.py, p6_off_check.py; the F-E case source
(oracle/fixture_kelp_edge.py, read only).

## Files you may write
oracle/p6/p6_off_r2_*.py (new), ~/data/staging/p6/biology_off_r2/, ~/bench-runs/p6-o4/ (worktree, scratch).

## Tests / budget / dependencies / out of scope
All self-checks PASS (a failure: stop and report, classified; never edit a check to pass) · 3 runs per part · main 882cb7fd
· out of scope: golden, manifests, freezing, tests, F-T.

## Report path
Final message; conductor saves orchestra/reports/P6-O4-oracle-keeper.md: files, sizes, sha256, wall / RSS, starting set
(design + counts), final status counts, each self-check, guard exceptions.
