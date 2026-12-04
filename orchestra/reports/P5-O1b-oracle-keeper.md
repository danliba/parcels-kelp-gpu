# P5-O1b fixture F-B — oracle-keeper — run 1 STOPPED (common-mode risk, role rule)
Brief: briefs/P5-O1b-oracle-keeper-fb.md · Cost: run 1 50,295 tokens, 16 tool uses, 35 s (from the agent's returned usage)
- Nothing run or written. Stop reason: the role rule (reference codes via run-oracle only; stop on shared code). F-B
  needs fork code in the sampler (convert_mesh), the gate-P4 CPU run, and bc9_counts; a convert_mesh fault would
  shift F-B and the GPU build together.
- Proposed independent checks: numpy-only band mask from the raw mesh vs the sampler (run-oracle); stock-KELP
  boundary run of the same starts compared per id / BC9-style counts.
- Conductor: F-B is fork-built by the approved contract (v1.78 F-B row, D-162; ordered D-180 D), as F-C / F-W / F-G
  were. Addendum 1 grants a written exception for this task; common-mode note goes in PROVENANCE.md. The independent
  checks go to the human as an optional report-only item. Run 2 spawned.
