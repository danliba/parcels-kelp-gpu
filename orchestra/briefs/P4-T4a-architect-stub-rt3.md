# P4-T4a — architect (opus, high) — kelp_device in the io stub; RT3 build order; runloop note

**Goal.** Three small items before the P4-T4b test pass. Date every amendment "2026-11-29, P4-T4a, <reason>" and keep
the old text visible.
1. **OPEN-67 (a) in the stub** (human, D-108 (1); MERGE_SPEC v1.39 O7 (2) as amended by P4-T1e).
   - src/parcels/kelp/io/interfaces.py:243-246 `OUTPUT_METADATA_KEYS` gains `"kelp_device"` at the END.
   - The `kelp_output_metadata` docstring (:262-268) lists it.
   - Nothing else in the file changes: no signature, no `_CONTRACT_NAMES` change, unless O7 (2) itself requires one
     (then report it).
   - This makes the frozen test_g32a_schema.py:212 (stub == test copy in tests/contract/output/_out.py:44-45) fail
     until P4-T4b updates the test copy. That is expected; both are committed together.
2. **RT3 build order** (D-115 (3)).
   - The RT3 test idea compares against "`kelp_record_builds` keys in build order", but that accessor returns keys
     ascending (io/interfaces.py:280-284), so the CPU build order cannot be read through it.
   - F-C (8) records/order.json (v1.65) holds the CPU build order: forward cycle day 9 -> 12 gives 9, 10, 0, 1;
     backward day 10 -> 8 gives 9, 10, 8. It was read from the private `_io._run_of(pset).build_counts` insertion
     order.
   - Decide whether this is a D-054 clarification. For example: RT3's test compares the GPU requested-record sequence
     with F-C records/order.json, and the v1.65 (8) wording is aligned. That changes no number, gate, tolerance or
     expected outcome.
   - If it is a clarification, write it and log it (DECISIONS append, "clarification (D-054)").
   - If resolving it needs a new accessor, a changed accessor contract, or anything else beyond a clarification: write
     nothing; give the options with your recommendation as a new OPEN row (v1.57 style), for the human.
3. **gates.yaml suites.runloop note (~:205-207).** "expected peak at least kelpstep's (about 3.3 GB)" becomes
   kelpstep's measured ~8.2 GB (D-111 / D-109). Text only. No flag or number change; MP1 decides by measured peak.
Change-log lines in MERGE_SPEC and the gates.yaml header: "P4-T4a, reason D-108 (1), D-115 (3), D-111".

**Files to read.**
- orchestra/DECISIONS.md D-108, D-111, D-114, D-115;
- orchestra/reports/P4-T2-oracle-keeper.md, orchestra/reports/P4-T1e-architect.md (issue 1);
- MERGE_SPEC.md:
  - v1.39 O7, O11;
  - v1.42 / v1.24 K7 (kelp_record_builds);
  - v1.50 RT3 (grep "| RT3 |");
  - v1.65 (8);
  - v1.66 G4.1 run_path row;
  - v1.37 MP1;
- src/parcels/kelp/io/interfaces.py; gates.yaml suites block.

**Files you may write.**
- /home/danliba/parcels-gpu/src/parcels/kelp/io/interfaces.py (item 1 only);
- /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md;
- /home/danliba/parcels-gpu/orchestra/contracts/gates.yaml (item 3 text only);
- /home/danliba/parcels-gpu/orchestra/DECISIONS.md (append).

**Tests that must pass.** None run (no Bash). gates.yaml stays valid YAML (the conductor parses it). The conductor
checks the stub's import and AST.
**Attempt budget.** One session. **Dependencies.** main bae2d3ce. **Out of scope.** tests/, _io.py, any other stub.

**Report.** Final message (section 8 template): file:line before/after for each item, and for item 2 either the
clarification text or the new OPEN row. The conductor saves orchestra/reports/P4-T4a-architect.md.
