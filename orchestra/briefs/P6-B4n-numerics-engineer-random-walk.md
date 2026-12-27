# P6-B4n — numerics-engineer — random walk: sub-steps, Kz file functions, kernel (BUILD task 4, module part)

Spawn only after task 3 is merged into main. Read orchestra/briefs/_phase6.md first (guard rules D-299 / D-300, mismatch
rule D-285). Then read MERGE_SPEC rows RW1-RW8 and KZ1-KZ9 (v1.89), TS3, BS6, BS8, MB1-MB5, FK8, FK9, VG4, the Kz names in
src/parcels/gpu/bio/interfaces.py and src/parcels/gpu/cuda/bio/interfaces.py, and orchestra/reports/P6-B12a-*.md, P6-B3a-*.md.

**Start from** your harness worktree (main with tasks 1+2 and 3 merged).

## Goal
Replace the task B4 placeholders:
- gpu/bio/_bio.py, host only (MB4): `read_kz_raw` (KZ2), `clean_kz` (KZ3, three disjoint counts), `kz_substeps` (RW4, read
  literally: each operation rounded once in the order written, no fused multiply-add), `build_kz_record` (KZ8).
- _bcore.py and the CPU twin: the file mode of the walk: time blend (KZ6), linear interpolation in z (KZ5), RW1 / RW2
  operation order, fold only when out of range (RW6), draws of RW5. The larger n of the two bracket records (RW4).
- cuda/bio/_biodev.py: `allocate_kz_slots`, `load_kz_record` (KZ7), the file mode in the biology kernel, its launch
  arguments and the GPU twin.
- Constant mode exists in B already and stays bit for bit as it is; it only needs `kz_substeps`.
- "linear" is the only Kz interpolation of Phase 6 (KZ5, D-280). Do not add another one.
- The step kernel (`_kernels.py`) stays unchanged. Report the biology kernel's parameter bytes (limit 4,096 B on sm_61). If
  it does not fit, stop and report with the numbers: how to split or pack the arguments is a decision, not a workaround.

## Files you may write
src/parcels/gpu/bio/_bio.py, _bcore.py; src/parcels/gpu/cuda/bio/_biodev.py. If an interfaces.py change seems needed, stop
and report it.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-B4n`, ORCHESTRA_LOCK_TIMEOUT=21600)
- bio, `-k g64`: all pass.
- biogpu --gpu, `-k "g65 or g610"`: all pass, including test_combined_all_processes_bitwise and the kernel scan.
- gpu --gpu, `-k "g43 or g41"`: all pass.
- KNOWN RISK, the well-mixed test (P6.G6.4 rw_well_mixed, rel 0.07) on the strong-curvature profile (KZ5): if it fails, do
  NOT change the scheme, the interpolation, the sub-step settings or the test. Record every value it reports, finish the
  rest of the task, and report it: that failure goes to the human.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: tasks 1+2 and 3 merged, F-KZ (golden, read-only).
- Out of scope: the run path (P6-B4i), the G6.4b sweep, Wc (B5), tests, contracts, tolerances.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. Use the Edit tool; no `sed -i`, no heredoc scripts. Never
  kill a process: the human may run an analysis on this laptop.
- Work only in your own worktree. Commit as you go; no co-author trailers, no push, no reset. THIS TASK IS NOT MERGED
  without the human (D-303).
- Log every guard refusal: the command, the message, what you did next.
- Final message (section 8) for orchestra/reports/P6-B4n-numerics-engineer.md: branch, commit, files, results ids,
  parameter bytes, the well-mixed values per profile and column against 0.07, failures with reasons, guard refusals,
  questions.
