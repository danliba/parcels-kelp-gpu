# P5-T1e — architect — Phase 5 contract fixes (D-163) (opus, high)
Brief: briefs/P5-T1e-architect-fixes.md · main checkout · committed by the conductor
Cost: 147,476 tokens, 83 tool uses, 442 s (architect, opus, high).

## Result
PASS — items 1-10 written, D-164 appended. Conductor: both YAML files and both stubs parse. No tolerance number,
threshold, test id, gate kind, suite, gpu flag, report path, signature, field or _CONTRACT_NAMES entry changed.

## What changed
1. v1.78 frozen-test paragraph: BH7 biology test (test_g44_plan.py::test_bh7_a_...) stops raising once PW4 adds the
   sort key (137 <= 140); logged frozen-test change (AC6) with its own approval, together with bytes_per_slot and the
   47 / 68 / 139 B tests. Proposal: biology = 140 - bytes_per_slot - staging + 1 raises "biology"; one byte less plans.
2. v1.72 row renamed writer_error_and_mode (horizon / metric / reason as YAML); v1.68 table gains P5.G5.7 reference_content.
3. BC12: + 100k layout (a) GPU month (~0.28 GB) and the KELP point (~1-2 h; disk bounded ~3.8 GB, perf-runner measures):
   14 fork runs, ~56.3 GB + KELP.
4. v1.20 item 3: G5.4 = 32 days cycle mode (t 0 -> 2,764,800 s); was 30.
5. gates.yaml P5 comment: judged R reports G5.2, G5.6, G5.8, G5.9; plus the G5.7 skip-is-FAIL sentence.
6. backend stub read_record_host field docstring follows GB2 (docstring only).
7. AC12, CK9 / CK11 extensions, P5a.G3.3b quantity: size + whole-file sha256 per file in order; realpath recorded, not
   compared; difference -> ValueError naming file and item.
8. v1.70 RW1 + test idea: F-W recorded orders (cycle [28,29,30,0,1,2,3], backward [11,12,10,9,8]); tests read F-W's
   records_order.json; <= 1 extra = RT3 lookahead.
9. v1.78 F-B row and BUILD split: P5-O1b after P5-I1 (gate-P4 CPU build + bench/release_case2.py, its commit in
   PROVENANCE); test skips without F-B; a skip at the Phase 5 head is a FAIL of G5.7 (check.py l.616 already counts a
   skip of an expected test as not passed).
10. Change-log entries in the three contract files; D-164.

## Left / out of scope, noticed
- v1.69 FW5's test idea still says 28..3, 4 (+ <= 1): stale like RW1; needs a one-line alignment (outside the brief).
- BH7 test proposal needs its own approval when PW4 lands.
- stream stub ForcingFileId (frozen dataclass) includes `path`; docstring does not say path is excluded from the AC12
  comparison (stub not in the brief's write list).
- AC12 / CK11 silent on saved vs resuming forcing lists of different length (proposal: ValueError naming `forcing`).
