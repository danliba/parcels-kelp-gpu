# P5-I1b — integration-engineer (sonnet, high) — finish P5-I1: AC12 forcing identity, smoke runs, G5.4 figure

**Continuation of P5-I1** (report orchestra/reports/P5-I1-integration-engineer.md; read it first). Original brief
orchestra/briefs/P5-I1-integration-backend-stream-bench.md: all its rules hold.

**Where to work (revised after run 1 of P5-I1b: worktree isolation forbids git in another worktree).** Your OWN
worktree. First bring in P5-I1's work with `git merge worktree-agent-a9a4c87016e2f8267` (a local branch; head
fdf2b978), then work and commit on your own branch. Real paths: src/parcels/kelp/io/_io.py,
src/parcels/kelp/run/_run.py. (Was: "The existing worktree .../agent-a9a4c87016e2f8267 … cd there for every command.")

**New rules (D-180 A, human).** Every code edit with the Write and Edit tools only: no heredocs, no `python -`, no
scripts that write files. The earlier patch script in the conductor's scratchpad must NOT be run; re-make the edit
with Edit. check.py runs as its own plain command, nothing chained. A refused command: stop that step and report it.

**Goal.**
1. AC12 (v1.77): the checkpoint meta key `forcing` in kelp.io._io `write_checkpoint` (forcing_file_identity of every
   forcing file the run read, W included as the fieldset lists it: check where W's path comes from), and the resume
   check in _run.py `_resumed_run` per AC12 (messages as the frozen runloop/test_g33b_forcing_identity.py reads them).
2. The docstring fix in bench/release_case2.py (layout a also needs convert_mesh, for k).
3. Smoke runs, scratch output only (/home/danliba/oracle-scratch/p5i1b/): bench/case2.py on layout (a) at 10k for
   1 day on fork_gpu and fork_cpu, and bench/cold_read.py once at 10k for 1 day; state BC7's fields present. Fix what
   breaks. Not benchmarks: no machine-lock exclusivity needed beyond what the scripts take.
4. test_g54_looped_run once via check.py: report the SK7 host RSS drift (R-012; 100 MB allowed) and the failures
   that need P5-B1 (AC7).
5. Before reporting: `git merge main` into your branch (main will carry P5-T4e's test_g23b change; if main has no
   commit naming P5-T4e yet, skip the merge and say so), then kelpstep and runloop in full.

**Tests that must pass** (task id P5-I1): runloop in full (G3.3b included); kelpstep in full (after the merge);
output in full; stream -k "g53 or gb8 or g42b"; bench/test_release_case2.py.

**Attempt budget.** 5 failing runs per signature. **Commits.** On the branch, no trailer.
**Report.** Final message = section 8 report: commit, results files per suite, smoke-run outputs, SK7 RSS figure.
Saved by the conductor as orchestra/reports/P5-I1b-integration-engineer.md.
