# P5-B1b — numerics-engineer (sonnet, high) — finish P5-B1: GB5 _nemo move and factory; verify AC1

**Continuation of P5-B1** (report orchestra/reports/P5-B1-numerics-engineer.md; read it first: it holds the settled
GB5 design). Original brief: orchestra/briefs/P5-B1-numerics-nemo-ac1-ac3-ac7.md (all its rules hold).

**Where to work (revised after run 1 of P5-B1b: worktree isolation forbids git in another worktree).** Your OWN worktree. First bring in P5-B1's commit with `git merge worktree-agent-ac078cad127d04e1c` (a local branch; head 6721308a), then work and commit on your own branch. Old text: "The existing worktree /home/danliba/parcels-gpu/.claude/worktrees/agent-ac078cad127d04e1c, branch
worktree-agent-ac078cad127d04e1c (head 6721308a). Do not create another worktree or branch; cd there for every command."

**New rules (D-180 A, human).**
- Every code edit with the Write and Edit tools only. No heredocs, no `python -`, no scripts that write files. To
  move code, Read the source lines and Write / Edit the new file.
- check.py runs as its own plain command (no `;` / `&&` chains, nothing before or after it).
- If a safety check or the guard refuses a command, do not rephrase or split it: stop that step and report it.

**GB5 decision (D-180 C (a)).** `_face` moves into _nemo with `_interp`; the architect writes this into GB5.

**Goal.**
1. GB5 per your settled design: parcels.gpu.cuda._nemo, the _kernels.py skeleton with the `step_kernel(nemo)` factory,
   `bind_device_module` / `device_module`, the cache-key qualname suffix, callers (_step, _parity, _devrun, _probes),
   _wdev host side importing from _nemo. Result-neutral (text and operation order unchanged).
2. P5-I1's registry exposes `gpu.backend.device_module` = "parcels.gpu.cuda._nemo" and
   `parcels.gpu.backend._registry.device_module_of(backend)` (P5-I1 branch, not merged yet). Do not edit backend/;
   keep the lazy default "parcels.gpu.cuda._nemo" so your branch works alone; describe the one-line call P5-B2 adds.
3. Remove the unused `_TWIN_EXTERNALS` and fix the docstring (the refused edit), with Edit.

**Tests that must pass** (task id P5-B1, from the worktree): stream test_g42b_reference_identity,
test_g43a_dispatcher_options, test_g43a_ledger_scan, test_g44a_context_reset, test_g51_time_interp (one
`check.py suite stream --gpu --task P5-B1 -k "g42b or g43a or g44a or g51_time_interp"`); suite gpu in full; kelpstep
in full (the one known failure test_g23b … device_cpu is being changed on main by P5-T4e; list it, do not fix it).

**Attempt budget.** 8 failing runs per signature (the earlier run used 0). **Commits.** On the branch, no trailer.
**Report.** Final message = section 8 report: commit, results files, per-file results, the P5-B2 hook line.
Saved by the conductor as orchestra/reports/P5-B1b-numerics-engineer.md.
