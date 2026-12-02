# P5-T1d — architect — consistency pass and approvals on the Phase 5 contract (opus, high)
Brief: briefs/P5-T1d-architect-consistency.md · main checkout, no branch · committed by the conductor
Cost: 259,000 tokens, 171 tool uses, 621 s (architect, opus, high).

## Result
PASS — consistency points 1-3 fixed; D-162 approvals written into MERGE_SPEC, YAML P5/P5a, stubs, D-160/D-161.
Conductor check: tolerances.yaml and gates.yaml parse (P5, P5a present); both stubs parse; remaining "pending human"
strings are "was" quotes and historical change-log entries only (spot-checked).

## What changed
- GB2 / GB4: the reader keeps RT4 (iii)'s per-read lookup of parcels.gpu.device._device.read_record_host; the
  GridBackend never bypasses it (patch point for P4 RT4/RT6 tests and bench/cold_read.py).
- OPEN-85..OPEN-96 -> OPEN-85..OPEN-97 (status paragraph, change log, v1.78 BUILD heading, D-160).
- Cold-read run in v1.78 P5-P1 and BC12 (13 fork runs, ~56 GB uncompressed, was 12 / ~50 GB); bench/cold_read.py in P5-I1.
- OPEN-85..97 resolutions "decided (x), approved 2026-12-01, human (D-162)"; BC3 fixed cell-uniform (OPEN-97 (a)).
- Markers flipped: MERGE_SPEC 136, tolerances.yaml 35, gates.yaml 27, backend stub 2, stream stub 2.
- Extensions (dated, old text kept): v1.20 item 3 (OPEN-88: 100-day soak G5.8 replaces the 223-day proxy, G5.5 deferred);
  v1.25 C6 (AO2: output_mode=<value> on the INFO line); v1.34 CK9 / CK11 (OPEN-96: meta key `forcing` with whole-file
  sha256, mismatch -> ValueError, missing key -> WARNING); v1.62 BH7 (OPEN-94: 60 B once the sort key exists, 135 B;
  until then 68 B / 139 B).
- No tolerance, threshold, test id, gate kind or suite changed.

## Tests
None run (architect has no Bash); parse checks by the conductor as above.

## Contract issues / Out of scope, noticed (architect)
1. BH7 frozen biology test (test_g44_plan.py::test_bh7_a_plan_with_the_biology_reservation_at_26_bytes_raises_naming_biology)
   stops raising once the sort key is built (51+60+26 = 137 <= 140); v1.78 names only the bytes_per_slot test.
2. Name mismatch: v1.72 "P5.G5.3 writer_error" vs tolerances.yaml / v1.78 `writer_error_and_mode`; v1.68 table lacks
   P5.G5.7 reference_content.
3. BC12 run count omits BC1's 100k layout (a) GPU month (~0.28 GB) and the KELP point.
4. v1.20 item 3 says G5.4 runs 30 days; SK7 / OPEN-90 (a) say 32 days.
5. gates.yaml P5 block comment names G5.2 / G5.6 / G5.8 as judged reports, not G5.9 (also R).
6. Backend stub field doc for read_record_host names parcels.gpu.device.interfaces.read_record_host "looked up as RT4
   requires" — misleading under RT4 (iii) / GB2.
7. AC12 / CK11: unclear whether the forcing path (realpath) counts as a difference; its test resumes an "unchanged copy".
- D-160 / D-161 titles still say "pending human" (status lines updated; titles kept as with D-099 / D-100).
