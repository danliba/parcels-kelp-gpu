# P5-I6 — integration-engineer — soak host-time profile option (PW9 input; human request 2026-12-05)

**Goal.** Add an opt-in host-time profile to bench/soak.py's worker so a perf-runner can rank where the soak's host time
per step goes (G5.8: SB1 0.831 s/step vs kernel 0.393 s, GPU idle 71 %). The human asked to check first the season-scale
bookkeeping the Phase 3 audit flagged (P3-AUDIT 9.3: per-step id->slot lookup, np.isin against the queue at every write,
queue copy at every release write; SB2 replaced these in Phase 4, the profile must show whether any cost remains), plus
output writes and daily releases, ranked by measured time on the soak scenario.
**Design.**
1. `soak.py run ... --profile` (default off; passed to the worker only; SK6 resume children never profiled). In the worker,
   pyinstrument (installed in the default env, 5.1.3; sampling, interval 0.001 s, async_mode "disabled") around the
   execute segments only (not setup); write `<out-dir>/profile.pyisession` (Session.save), `<out-dir>/profile.txt`
   (text, show_all off, unicode off) and `<out-dir>/profile.html`.
2. A category table in the result JSON `result.worker.profile`: total sampled host time and the share per category,
   computed from the session's frame tree (self + children time of the named frames, no double counting: a frame
   counts in the first matching category on its path from the root). Categories, matched by file and function name
   (list the exact matches in the README and the JSON):
   (a) user-kernel round trip (HD2 (iv): the download / upload of the active columns around Python user kernels and the
       user kernel calls themselves, e.g. the soak's Lifetime);
   (b) id->slot map (SB2 (1)); (c) queue membership (SB2 (2), mark_queued / is_queued / output code assembly);
   (d) release queue pop and release write (SB2 (3), daily releases); (e) output writes (staging, the async writer
       handoff, parquet); (f) room writes / sweeps (retired backlog); (g) record loads / prefetch handshake;
   (h) kernel launch and synchronisation waits (time the host spends waiting for the GPU); (i) other (top 15 frames
       by self time listed).
   Also per-step wall split, unchanged from today's SK8 fields.
3. Also the CUDA-event kernel time per day, unchanged.
**Files you may write.** bench/soak.py, bench/test_soak.py, bench/README.md (soak section). No src/, tests/.
**Tests.** `orchestra/bin/run python -m pytest bench -q` all pass; new no-GPU tests: the category matcher on a synthetic
frame tree (first-match rule, no double counting, shares sum to 1 with "other"), `--profile` off leaves the worker's
JSON unchanged (no profile key). No GPU runs (the perf-runner runs it).
**Branch.** From main (8afbc759 or later; bench as merged by P5-I5). **Attempt budget.** 3.
**Rules.** Write / Edit tools only for files (no heredocs, sed, patch scripts); one command per Bash call; Python via
orchestra/bin/run; a refused command: stop and report. Commit on your branch, no co-author trailers.
**Report.** Final message = section 8 report (branch, commit, the category match list, test count); saved by the
conductor as orchestra/reports/P5-I6-integration-engineer.md.
