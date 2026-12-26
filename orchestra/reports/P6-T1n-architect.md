# P6-T1n architect report: contract texts for M1, M2, M3 (D-296)
Brief: briefs/P6-T1n-architect-m1-m3-texts.md · Saved by the conductor (condensed). MERGE_SPEC v2.00.
Interface docstrings: branch p6-if12-stubs (head commit "P6-T1n: ..."); archive re-written.

- M1: BS6 (4) and test idea, BS5, IF3. The biology kernel writes state 0 for a PENDING / ACTIVE slot already DEAD when it
  starts, nothing else of that slot. One int32 constant store; math mode unchanged.
- M3: AC12 (v) and test idea, BS12, notes in CK9 / CK11. With [biology], temperature_file is the last forcing file; one
  entry if it is the fieldset's T; without [biology] nothing changes.
- M2: release set of the neutral-settings run = W10 10k + the 27 F-E "S2" starts (~/data/golden/p2/kelp_edge/cases.npz,
  fixture order, column 0; ids 10000-10026; t = 0). The test fails if no larva is OUTSIDE at step 72. Per the architect,
  F-OFF's provenance has 0 of 10,000 W10 larvae OUTSIDE at step 72, in line with B12b's finding.
- Conductor's check: both YAML files parse, same keys, only 5 text fields changed; 27 "S2" rows in the fixture.

## Questions for the human
1. A moved temperature file resumes only through a link at the old path (resume reads the saved path). Enough, or add a
   way to give a new path (signature change)?
2. T and temperature_file one file at write but two copies at resume: refused by the length rule. Acceptable?
3. kz_file has the same gap with kz_source = "file". Same check when B4 is built?
4. BS12 "a resume with a different [biology] table is refused": resume never receives a second table. Keep or reword?

Cost: 346,286 tokens, 130 tool uses, 366.9 s (agent usage).
