# P5-P3c perf-runner report: built-in lifetime BC13 pair probes, N = 2,000,000

Brief: orchestra/briefs/P5-P3c-perf-runner-bl-pair.md (builds, command form and rules from P5-P3b).

## Runs (10 probes, layout a, --probe, 5 repeats per build)

| tag | N | exit status |
|---|---|---|
| B_2000000_r1 | 2,000,000 | 0 |
| C_2000000_r1 | 2,000,000 | 0 |
| B_2000000_r2 | 2,000,000 | 0 |
| C_2000000_r2 | 2,000,000 | 0 |
| B_2000000_r3 | 2,000,000 | 0 |
| C_2000000_r3 | 2,000,000 | 0 |
| B_2000000_r4 | 2,000,000 | 0 |
| C_2000000_r4 | 2,000,000 | 0 |
| B_2000000_r5 | 2,000,000 | 0 |
| C_2000000_r5 | 2,000,000 | 0 |

Order: B C B C B C B C B C, as specified. Out dirs: /home/danliba/bench-runs/case2/bl/<B|C>_a_2000000_r<k>. JSON dir: /home/danliba/bench-runs/case2/json-bl (10 files with _2000000 in the name). JSONs were not read; no tables were written.

## Deviation

Procedure error: after launching B r1 I launched C r1 before B r1 had reported completion, so B r1 and C r1 ran concurrently. Both exited 0. The driver takes the machine lock itself, so the runs may have serialized on that lock, but I did not verify this. Wall-clock overlap is not known. Every later probe was launched only after the previous one's completion notice. The overlap may affect the timing of B r1 and C r1, and the conductor should decide whether to treat them as valid. No runs were killed, rerun or altered.

## Builds

- B: /home/danliba/bench-runs/gates-f5d23bbf, fork commit f5d23bbf, clean.
- C: /home/danliba/bench-runs/bl-cand, fork commit 45100f22, uncommitted change `src/parcels/kelp/run/interfaces.py` (lifetime_s stub, expected per brief).
- Release file: /home/danliba/bench-runs/case2/release/release_layout_a_2000000.npz, sha256 64f05cfdd0ca0434117c439d47cb53b2776ebba0910c29ee9be38eed77ba14ce.

## Environment block (ORCHESTRA.md section 7)

- Machine lock: held by each driver run (ORCHESTRA_LOCK_TIMEOUT=43200, driver-managed, no outer lock).
- CPU: Intel(R) Core(TM) i5-9400F CPU @ 2.90GHz; governor: not readable under WSL2 (n/a).
- WSL2 memory limit (.wslconfig): memory=10GB.
- GPU: NVIDIA GeForce RTX 2060; driver 621.40; CUDA version: not captured (nvidia-smi grep returned nothing).
- numba 0.68.1; numba-cuda 0.30.4.
- Fork commits: B f5d23bbf, C 45100f22.
- Model IDs of agents that built the code: not collected in this task (perf-runner only ran the probes; model of this runner: claude-haiku-5-5).
- Not recorded: package versions beyond numba and numba-cuda.

## Not done

No table or computed statistic was produced (conductor computes them). No commit was made.

Cost: 29,156 tokens, 21 tool uses, 1,082 s (recorded by the conductor).
