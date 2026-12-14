# parcels-kelp-gpu

An experimental fork of [Parcels](https://github.com/Parcels-code/Parcels) v4 that adds
[KELP](https://github.com/CliDyn/kelp)'s exact NEMO C-grid numerics (interpolation, element search,
RK4 step and counter-based RNG) and ports them to the GPU with numba-cuda. It is meant for laptops and
desktops and has been tested on an NVIDIA RTX 2060 under WSL2. It is being built for jack mackerel
larval connectivity studies off Peru, driven by GLORYS12. This is personal research code and a work
in progress, **not the official Parcels**. Interfaces and results may change without notice.

## Status

- **Phases 0–4: done.**
- **Phase 5 (performance, prefetch, soak, built-in lifetime): gated PASS-WITH-ISSUES** (tag `gate-P5`;
  [phase report](orchestra/reports/PHASE-P5.md)).
- **Phase 5X (follow-up: memory-leak check, a 100-day soak, timer check, further tuning): in progress.**
- **Phase 6 (larval biology): next.**

### Phase 5: case 2 (realistic)

Case 2 is a month off Peru (GLORYS12, October 2013, dt 1200 s) with particles released daily over the
month and output every 4 h. Nanoseconds per particle-step for the whole run (execute time divided by
particle-steps), release layout (a), RTX 2060 and i5-9400F:

| Particles | fork GPU (RTX 2060)⁴ | fork CPU (6 cores)¹ | KELP (6 cores)² | WY GPU (comparison)³ | GPU speedup over KELP² | GPU speedup over fork CPU¹ | GPU speedup over WY |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1M | 196 | 3,425 | 2,963 | 550 | 15.1× | 17.5× | 2.8× |
| 2M | 190 | 3,273 | 2,778 | —⁵ | 14.6× | 17.2× | — |

First view on one desktop (RTX 2060, i5-9400F); not an official benchmark.
Smaller sizes are dominated by variable setup time on this machine; not shown.

stock Parcels (1 core) stopped with a grid-search error (R-007) on day 9 at 1k; see the
[report](orchestra/perf/P5-G5.6-bench-case2.md) (part C).

"—" means not run at that size. Speedups are ratios of the
ns-per-particle-step figures in the table. The codes differ in scheme and output, so the numbers are shown side by
side, not as a like-for-like race (details and the list of differences in the
[case 2 report](orchestra/perf/P5-G5.6-bench-case2.md), sections 12 and "Four-code ladder").

1. The fork's CPU path is the bit-identical reference implementation, not performance-optimised; it is slower
   than KELP. The meaningful speed comparisons are vs KELP and vs WY GPU (comparison). Fork CPU after tuning
   (commit eebdf70c), single runs (case 2 report, section "P5X-P2").
2. KELP releases all particles at t = 0, so its basis is N × 2160 particle-steps; the other codes count
   released particle-steps only. The speedup over KELP therefore compares different particle-step bases.
3. A separate GPU fork of Parcels, run as a comparison point with stock Parcels' RK4 scheme.
4. Fork GPU after tuning (commit eebdf70c), from the execute times in the
   [final ladder](orchestra/perf/P5-P4-final-ladder.md) and the released particle-steps of the case 2 report.
5. Not run: the 1M run already reserved 4.93 GB of the card's 6 GB.

**Tuning.** On the kernel benchmark (ns per particle-step in the step loop) Phase 5's tuning made the
GPU **1.14×, 1.39× and 1.35× faster** at 100k, 1M and 2M ([final ladder](orchestra/perf/P5-P4-final-ladder.md)).
The 2–3× target was not reached and carries over to Phase 5X. In the profiled 32-day soak, execute time
fell from 2,024 s to 424 s (**4.8×**) between the earlier profiled soak and the build with the built-in GPU
lifetime ([soak report](orchestra/perf/P5-P3a-bl-identity-soak.md)). The built-in lifetime is
bit-identical to the Python Lifetime kernel on CPU and GPU in all six test scenarios
([phase report](orchestra/reports/PHASE-P5.md)).

**Correctness.** Fork GPU against fork CPU over the month (1M and 2M, three release layouts): zero
status-code differences; the largest horizontal gap at day 30 is 4.9e-8 m for layout (a) at 1M and at
most 4.3e-4 m (coastal layout (c), 2M); vertical gaps are at most 2.6e-11 m
([case 2 report, section 8](orchestra/perf/P5-G5.6-bench-case2.md)). Every tuning change kept a coastal
reference run (layout (c), 100k, 10 days) bit-identical to the run before it.

### Phase 4: case 1 (idealised)

The GPU step matches the CPU/KELP reference: per-step results are
bit-identical, and after 10 days 8,998 of 9,000 trajectories are bit-identical, the rest within
4e-10 m. In the G4.6 best-case benchmark (30 repeated start positions), the GPU run is about **13× faster than KELP on 6 CPU cores**
(case 1: 10 days, dt 1200 s; RTX 2060 vs i5-9400F). Execute times in seconds for 10 days:

| Particles | fork GPU (RTX 2060) | fork CPU (6 cores) | KELP (6 cores) | stock Parcels (1 core) | GPU speedup over fork CPU | GPU speedup over KELP |
|---|---:|---:|---:|---:|---:|---:|
| 1k | 8.2 | 183 | 113 | 20.1 | 22.3× | 13.8× |
| 10k | 9.5 | 193 | — | — | 20.3× | — |
| 100k | 19.9 | 315 | 252 | 359 | 15.8× | 12.7× |
| 1M | 128 | 1,670 | 1,566\* | 4,473\* | 13.0× | 12.2×\* |
| 2M | 252 | 3,314 | — | — | 13.2× | — |

\* Phase 0 (G0.3) baseline, timed with time.time instead of perf_counter; re-runs at 1k and 100k were
2.5–7% faster than G0.3.

"—" means not run at that size. Details in the [G4.6 report](orchestra/perf/P4-G4.6-bench-case1.md).

Figure: [docs/figures/g46-benchmark-case1.png](docs/figures/g46-benchmark-case1.png)

The original Parcels README is kept in [README.parcels.md](README.parcels.md).

## Credits and licences

- **Parcels**: [Parcels-code/Parcels](https://github.com/Parcels-code/Parcels), MIT licence
  ([LICENSE.md](LICENSE.md)). This repository is a fork of Parcels v4.
- **KELP**: [CliDyn/kelp](https://github.com/CliDyn/kelp), BSD-3-Clause, © 2026 Ivan Kuznetsov.
  The modules that copy or reimplement KELP code carry its licence in their headers; the full text is
  in [licenses/KELP-BSD-3-Clause.txt](licenses/KELP-BSD-3-Clause.txt).
