# parcels-kelp-gpu

An experimental fork of [Parcels](https://github.com/Parcels-code/Parcels) v4 that adds
[KELP](https://github.com/CliDyn/kelp)'s exact NEMO C-grid numerics (interpolation, element search,
RK4 step and counter-based RNG) and ports them to the GPU with numba-cuda. It is meant for laptops and
desktops and has been tested on an NVIDIA RTX 2060 under WSL2. It is being built for jack mackerel
larval connectivity studies off Peru, driven by GLORYS12. This is personal research code and a work
in progress, **not the official Parcels**. Interfaces and results may change without notice.

## Status

- **Phases 0–4: done.** The GPU step matches the CPU/KELP reference: per-step results are
  bit-identical, and after 10 days 8,998 of 9,000 trajectories are bit-identical, the rest within
  4e-10 m. In the G4.6 best-case benchmark (30 repeated start positions; a realistic spread-release
  benchmark follows in Phase 5), the GPU run is about **13× faster than KELP on 6 CPU cores**
  (case 1: 10 days, dt 1200 s; RTX 2060 vs i5-9400F).
  See [the benchmark figure](orchestra/perf/P4-G4.6-benchmark.png) and
  [report](orchestra/perf/P4-G4.6-bench-case1.md).
- **Phase 5: in progress.**

![G4.6 benchmark](orchestra/perf/P4-G4.6-benchmark.png)

The original Parcels README is kept in [README.parcels.md](README.parcels.md).

## Credits and licences

- **Parcels**: [Parcels-code/Parcels](https://github.com/Parcels-code/Parcels), MIT licence
  ([LICENSE.md](LICENSE.md)). This repository is a fork of Parcels v4.
- **KELP**: [CliDyn/kelp](https://github.com/CliDyn/kelp), BSD-3-Clause, © 2026 Ivan Kuznetsov.
  The modules that copy or reimplement KELP code carry its licence in their headers; the full text is
  in [licenses/KELP-BSD-3-Clause.txt](licenses/KELP-BSD-3-Clause.txt).
