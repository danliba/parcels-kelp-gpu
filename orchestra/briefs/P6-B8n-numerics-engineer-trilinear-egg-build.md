# P6-B8n numerics-engineer: trilinear temperature, egg development, beaching recorded (build)
Read orchestra/briefs/_phase6.md, D-308, D-309, D-311 first.

**Goal.** Implement MERGE_SPEC v2.02 on the CPU and the GPU, bit for bit equal. Results first: G1 and G2 runs wait for this.
**Start.** In your worktree: branch p6-b8n at the stub commit the conductor names in the prompt (contract v2.02 + stubs, on main).
**Read.** MERGE_SPEC TS2-TS4, GR3, GR4, GR7-GR9, MB1-MB5, BS8-BS11, BC1, LT4, BO1, IF5 (5), (6); src/parcels/gpu/bio/_bcore.py, _bio.py;
src/parcels/gpu/cuda/bio/_biodev.py; kelp/_conversion.py; gpu/device/_device.py; kelp/run/_run.py; kelp/io/_io.py.
**Write.** Those files (src/parcels/kelp/_conversion.py included). No interfaces.py, no tests, no contracts.

**What**
1. `_sample_t` becomes TS2's trilinear rule in the stated operation order, one source for both builds; NaN of a land point → TS4's failure state,
   counted. `convert_mesh` carries glamt, gphit (as commit 01d56d11 of task 3 does; take its form to keep the later merge small) and gdept_1d.
2. `bio_exp` (MB4), eggs (GR7, GR8), storage of F as −F in `bio_length` (GR9), hatching step with that step's growth, settings and host scalar f0.
3. Beaching recorded (BS9). Output length 0.0 for eggs, dead eggs included; checkpoint holds the raw column.
4. The static array `bio_t_axes` in the memory plan, so that plan == ledger.
Migration, mixing, lethal rule, the step kernel and biology off stay as they are.

**Must pass** (`ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite ... --task P6-B8n`)
- First: `biogpu --gpu -k g610` (biology off unchanged) and `gpu --gpu -k "g43 or g44"`.
- The new tests come from P6-T2t (branch p6-t2t-tests), written in parallel. When your code is committed, merge the branch's current state into a
  trial branch p6-b8n-trial and run bio (full) and biogpu --gpu (full). Expected failures: tasks 3 and 4, F-PROTO, the two retired files. A test
  that seems wrong: report it with the clause, do not edit it.
- Report: kernel parameter bytes read from the PTX (limit 4,096), plan and ledger bytes.
**Budget.** 5 attempts per failure signature. If the 0.5 s limit or any tolerance fails: stop and report.
**Working rules.** One command per Bash call; suites in the background, no polling; Edit tool, no `sed -i`, no heredocs; commit as you go, no
co-author trailer, no push; after a guard refusal do not retry with another command, log it. Your turns are limited (about 80): commit
early and keep some for the report.
**Out of scope.** Tasks 3 and 4, bench/, tools/, boundary handling beyond the contract's default.
**Report** (final message; reports/P6-B8n-numerics-engineer.md): branch, commits, results ids, bytes, failures with reasons, refusals.
