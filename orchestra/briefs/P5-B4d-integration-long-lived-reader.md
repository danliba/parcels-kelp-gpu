# P5-B4d — integration-engineer — one long-lived reader thread per particle set (D-220, RT4)
**Goal.** Change the reader fix so that each GPU particle set owns ONE long-lived host reader thread (RT4 "one host
thread per set"), started at the set's first use and reused by every execute call (work handed over by a queue / event),
instead of a new thread per execute call. The thread is stopped and joined when the set is finalized / closed, under
the unchanged stuck-thread rules: RL1 registry, RL2 finalizer join with the 120 s bound and E1 + stderr, RL3
ensure_reader_threads_stopped(), RL4 closers, RL5 refusals, RL6 exit handler (E3, os._exit(70), sticky per OPEN-118
(c)), RL7 reset wrappers (W1 one unwrapped line). An idle long-lived thread must stop promptly when asked (a close
with a live idle reader waits up to 120 s and is refused only if the thread does not stop; D-216 confirmation).
Results must stay bit-identical (prefetch semantics, record order, RT4 (iii) read_record_host seam unchanged).
No strong reference from the thread / registry to the set (keep the B4b2 probe result: weak refs; the set must still be
collectable; the finalizer stops the thread). If any contract line (RT4, CX5, RL1-RL7) does not fit a long-lived
thread, STOP and report the exact line; do not decide it.
**Setup.** Your own worktree only. `git merge --no-edit e605a6e7` (B5: 00d12dfd RL1-RL6 + RL7), then
`git merge --no-edit main` (tests incl. P5-T4p). Never reset or stash. One plain command per Bash call (no pipes,
&&, ;). Python via orchestra/bin/run. Commit on your branch.
**Files to read.** MERGE_SPEC RT4, CX5, v1.80 RL1-RL8; DECISIONS D-212 to D-220; reports P5-B4-integration-engineer.md
(B4, B4b, B4c, arena), P5-B5-numerics-engineer.md; src/parcels/gpu/stream/_stream.py, gpu/device/_device.py,
gpu/_wfield.py, gpu/cuda/_context.py, gpu/interfaces.py (read); orchestra/archive/P5-B4b-probe_reader_refs.py.
**Files you may write.** src/parcels/gpu/** except interfaces.py files; tools/ (probe only). Not tests/, not orchestra/
except your report.
**Contract sections.** RT4, CX5, RL1-RL8, AC3.
**Tests that must pass (you run, under the machine lock, one at a time):** gpu suite (271, incl. G4.2e T1-T5 with the
RL8 stub applied UNCOMMITTED from orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff — it lands in the
merge commit, D-205); `stream --gpu -k g54_looped` once; the B4b2 reference probe (no strong ref). The conductor runs
the 5/5 SK4 A/B, the two full stream runs and the other suites.
**Attempt budget.** 3 build attempts; stop and report after the third failure.
**Dependencies.** 00d12dfd (B4b), e605a6e7 (B5 RL7), a19b69e7 (P5-T4p tests).
**Out of scope.** tests, contracts, tolerances, env-var settings (D-218), the SK4 root cause hunt (tracing is D-219 (3)).
**Report.** orchestra/reports/P5-B4-integration-engineer.md, new section "P5-B4d": design, thread lifecycle, per-day
thread count and RSS slope of your g54 run, results ids, Cost line left for the conductor.
