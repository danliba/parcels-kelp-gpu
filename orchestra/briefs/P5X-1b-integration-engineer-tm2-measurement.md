# P5X-1b — integration-engineer — TM2 bounded measurement and proposed A1 epsilon (D-231)

**Goal.** One bounded measurement to explain TM2's rare event-above-host excursions and to give the human the evidence
for an A1 epsilon (`event_s <= host_s * (1 + eps)`). Measurement and analysis only: no change to src/, tests/,
contracts or tolerances (TM2 stays strict until the human approves a number). Also answer: does the excursion affect
the other G4.5 timings (step-kernel event times, W kernels / record uploads, LT1's longest timed launch)?

**Read.** orchestra/reports/P5X-1-integration-engineer.md (previous pass); its scripts and data in
/home/danliba/bench-runs/p5x1-evidence/ (gs1_instr.py, exp3.py (nvidia-smi series), analyze*.py, run1-3/rec_x.json);
MERGE_SPEC rows TM1-TM3, LT1, LT2, PB5; tolerances.yaml P4.G4.5 launch_time; src/parcels/gpu/device/_device.py
(`_timed_transfer`, `_resolve_launches`, the step-kernel launch path); tests/contract/gpu/test_g45_launch_time.py,
_g45lib.py.

**Do.**
1. Historical evidence first (no GPU): from every gpu results JSON in ~/.orchestra-results/gpu/ that carries G4.5's
   launch stats for GS1 (the passing and the 10 failing runs: 17, 34, 46, 57, 60, 61, 294-296, 368), the distribution
   of event_s / host_s for the tightly bracketed launches (gathers), per run: median, p99, max, count ≥ 1.0. Where the
   JSON lacks per-launch data, say so. This is the population the epsilon must cover.
2. Measurement: 10 instrumented GS1 runs (the previous gs1_instr.py or an improved copy in your scratchpad), one at a
   time under the gpu lock, with an nvidia-smi log (graphics / SM / memory clocks, P-state, power, temperature,
   utilisation) at ≤ 200 ms during each run, time-aligned to the launch records. Record for EVERY launch kind (gather,
   scatter, step kernel, W kernel / record upload) the event time and a tight host bracket (t1 - t0 around the
   synchronised pair), plus the control probe. Mix conditions within the budget: some runs on a quiet machine, some
   right after a full GPU warm-up / with the GPU at idle P8 before the start (the excursion may be a power-state
   transition), to try to provoke the excursion.
3. Analysis: ratio distribution per launch kind and per run; any launch with ratio ≥ 1.0 and the aligned GPU clock /
   P-state at that moment; whether the step-kernel and other event-timed quantities shift by the same factor (the
   impact on G4.5's gated LT1 value and the reported medians / p95).
4. Proposal: an A1 epsilon with its basis (e.g. max observed historical + measured excursion, with a stated margin),
   the expected false-failure rate under it, and the contract sentence (event and host clocks independent). Also say
   if a lower bound (A2) would be useful. The human decides; you propose.

**Files you may write.** Scratch scripts and data only under /home/danliba/bench-runs/p5x1b-evidence/ (create it; keep
everything there so it survives). Nothing in the repo. No commit.

**Machine.** You are the only heavy job (the conductor keeps the machine free). GPU runs under
`orchestra/bin/lock.py gpu`; one at a time. Budget ~10 GS1 runs (≈ 1-1.5 h GPU); stop and report if it would exceed 2 h.

**Rules.** Python only via orchestra/bin/run. Write files with the Write tool; run ONE simple command per Bash call (no
heredocs, pipes, `&&` chains or `cd`; absolute paths); read files with the Read tool. nvidia-smi may be started in the
background and must be stopped by you (only processes you started). A refused command: stop and report, do not
rephrase. Final message: section 8 report (Result, What changed, Tests / runs, Attempts, Contract issues, Out of scope
noticed) with every evidence path, the table of step 1, the per-kind ratios, the clock alignment of any excursion, the
impact on other G4.5 timings, and the proposed epsilon. Saved by the conductor as
orchestra/reports/P5X-1b-integration-engineer.md.

**Dependencies.** P5X-1 (report saved). **Out of scope.** Any code / test / contract / tolerance change; tuning.
**Attempt budget.** One measurement pass (10 runs); no fix attempts.
