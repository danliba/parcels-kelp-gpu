# P4-I1b GPU run path — integration-engineer

Brief: orchestra/briefs/P4-I1b-integration-gpu-run-path.md. Branch worktree-agent-ae2a964a562b9db82, commit 597903e1
(on 79c5ab4f).
Cost: 381,630 tokens, 127 tool uses, 4,344 s. It hit the 80-turn limit, then handed back after its last suite run.

## Result (agent)
The GPU run path is written but has never run against real kernels (P4-B2 not merged). The CPU suites are green.

Files written: _device.py, _run.py, _io.py, _core/particleset.py (MX1), bench/{bench,worker}.py, bench/README.md.
- **_device.py:**
  - `_GpuSet`, the accessors on a GPU set;
  - the prefetcher: daemon `parcels-kelp-prefetch`, calling the module-global `read_record_host`; two pinned staging
    buffers with a pageable fallback; RT3 lookahead; late / cold accounting and `loads`; a reader exception re-raised
    as "reading record N failed";
  - transfer counts per sync point, launch timing (PB5, TM2).
- **_run.py:**
  - K3 "cuda" (no CPU fallback); plan then allocate then upload; resume with the stored capacity and an RD2 refusal
    before allocation;
  - the plan INFO line once per set;
  - HD2 sync points; CX3; SB2 (2) queue flag.
- **_io.py:** kelp_output_codes uses the queue flag; checkpoint build gpu_name / driver / cuda_runtime; checkpoint D2H.
- **MX1:** `_check_path_not_mixed` at the top of execute.
- **bench:**
  - the fork_gpu contender (machine lock, then gpu lock), `--jit-cache cold|warm`, `crossover`;
  - BR3 / BR4 fields;
  - not run.

Agent suite runs (dirty tree at 79c5ab4f, same code as 597903e1, by its account):
- kelpstep 217/218 (cx2 -> B2), runloop 116/116, output 80/80, gpu test_g44_plan 19/22 (B2 stubs);
- conversion and wfield not run.

Scratch smoke test against a fake NumPy cuda API on the RTX 2060 (500 particles, 36 + 72 steps):
- loads (0, 1, 2), one wait per step;
- the reader failure at record 3 is named;
- a 6 s delay gives late_count 1.

## Risks for P4-B3 (agent)
1. static_bytes = sum of nbytes of the CPU StepMesh.search arrays; may differ from what B2 uploads (ledger vs plan,
   test_fk5).
2. W kernel and gather / scatter timing via CUDA events in the run path; kernel names by substring
   ("gather" / "scatter" / "w").
3. Sync-point counting in _GpuSet.
4. Resume: `loads` starts empty; cold loads at the first step.
5. Two pinned buffers per set.
6. The device step mesh is rebuilt per set.
7. BR4 model ids unknown (model_id null).
8. Subset transfers with unsorted slots rely on B2.

Left for P4-B3: test_g41_run_path, test_g42_prefetch, test_g41_resume, the GS1-dependent files, 3 test_g44_plan tests.

## Conductor merge check
- `verify_manifests branch`: 7 files, 0 outside the engineering paths. `check`: OK.
- Suites re-run at the clean commit 597903e1: kelpstep, runloop, output, conversion, wfield (results below when done).
