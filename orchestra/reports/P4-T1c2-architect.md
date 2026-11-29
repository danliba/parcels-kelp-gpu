# P4-T1c2 write the approved options' consequences into their rows (D-104) — architect (opus, high)
Brief: orchestra/briefs/P4-T1c2-architect-approved-option-rows.md · main checkout · Commits: none
(Saved by the conductor from the agent's final message; condensed.)

## Result
PASS-WITH-ISSUES. Six amendments + change-log entry (MERGE_SPEC.md 357-367), MERGE_SPEC only. Number check: OPEN-53's
cell (88 -> 117.5 MB, 352 -> 470 MB) agrees with v1.50 RT1 (117,539,760 B) and v1.51 AS1 (470,159,040 B).

## What changed (all marked "2026-11-29, P4-T1c2, OPEN-5x (a), D-104", old text kept as "was: ...")
1. :1209 v1.19 B3 (OPEN-53): w float64 on the device, 117.5 MB (117,539,760 B); test formula 4·2·K·ny·nx + 8·(K+1)·ny·nx.
2. :1210 v1.19 B4 (OPEN-53): Peru ring 4 × 117.5 = 470 MB (not named in the brief; the number is OPEN-53 (a)'s;
   conductor accepted).
3. :1174 v1.17 M2 test idea (2) (OPEN-52): PTX of the scan twin (v1.48 FK11 (1), compile_scan_twin).
4. :1735 v1.34 CK9 (OPEN-56): `build` meta key per v1.54 RD3, provenance only; format version stays 1.
5. :1737 v1.34 CK11 (OPEN-57): step (1b), OPEN-57 (a)'s checks verbatim (pointer v1.56 A3-3, gate P4a G3.3a).
6. :1379 v1.25 C6 (OPEN-50): `device=<value>` appended to the INFO line (v1.47 DM5).

## Tests
None run. Conductor check: diff vs the post-P4-T1c snapshot touches only the change log and rows M2, B3, B4, C6, CK9,
CK11; gates.yaml / tolerances.yaml untouched.

## Contract issues
1. v1.39 O7 NOT written: OPEN-50 (a) says the device goes "in the output metadata" and "part B lists the metadata
   key"; part B lists none. Needs a key name, its place in O7 (2)'s ordered list, and whether OUTPUT_METADATA_KEYS
   (src/parcels/kelp/io/interfaces.py) grows, which touches the frozen G3.2a / O11 schema tests. -> human (OPEN-67).
2. B4 edited (see 2).
3. B3 "≈ 146 MB with T and S" and B4 "584 MB with T, S" now inconsistent with float64 w; v1.50 RT1 / v1.62 BH6 give
   175,727,760 B per slot with T and S (702,911,040 B at depth 4). Left for a follow-up.

## Out of scope, noticed
- CK11's resume INFO line lacks `device=` (fully determined by v1.54 RD2).
- v1.17 M4's G4.3 check still says PTX; OPEN-52 (a) / FK11 (2) check the production build's LLVM IR.
- Part A header ~2160 wording, still true.

Cost: 100,488 tokens, 41 tool uses, 196 s (opus, high).
