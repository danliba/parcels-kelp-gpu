# P6-B8p: Exp B prototype, settings files and report script (integration-engineer, 2026-12-28; condensed by the conductor)
Commits 11474bca, 2bbae6bf (bench/expb/ only), merged into main. PASS.

- run_proto_g1.toml, run_proto_g2.toml: D-316's values; they differ only in the two growth lines and comments. `check`: 220,000 larvae, 30 days.
- report_proto.py: identity check first (bit for bit, no tolerance), then the tables per release day and the maps. run_expb.py also copies settings.toml.
- Choices of the engineer, accepted by the conductor: lengths, distances and maps use living larvae; dead or alive comes from the last row up to day 20;
  larvae that left the domain are counted apart from lethal temperature and included in the dead total; maps are zoomed to the larvae.
- Tests: bench/expb/test_expb.py 20 passed.
- Small CPU run (150 larvae, 30 days, G1 and G2; machinery only): every larva has a row at exactly day 20, none later; trajectories bit-identical. About
  17 min per run and 5.2 to 5.7 GiB of host memory, on the shared laptop.
- Report on the full files: about 2 GB and a minute expected.
- `run_expb.py run` refuses an existing run folder: gpu_memory.csv must be copied in after the run. No commits in the checkout during a run (run.json
  reads the commit at the end).
- Slip: two stray files made in bench/expb/, moved to the scratch area, not committed. No guard refusals. No contract issue, no bug found in src/.

Cost: 147,106 tokens, 74 tool uses, 2,680.9 s.
