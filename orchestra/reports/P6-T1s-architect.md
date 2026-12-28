[Saved by the conductor, text of the agent unchanged below. **PARKED, NOT APPLIED**: wording only, nothing blocks on it (order: no contract round unless something blocks), and B9 would make G6.5 fail as "missing" until tasks 3 and 4 are merged. To be applied by the architect with that merge. The four left-out items at the end go to the human with it.]

# P6-T1s architect report: v2.03, decided wording only

**No commit, no file edited.** My worktree (`agent-a6f6ddd3842acfa68`, HEAD 158d3d85) holds contract v2.01: no v2.02 text in it. As you instructed, I return every edit as exact old and new text, to be applied on branch p6-v203 at 8266c00f.

- **Source of the old text:** `/home/danli/parcels-gpu/.claude/worktrees/agent-a5d906ee4b5cc2963/orchestra/contracts/`. That checkout is on branch p6-b8n, not p6-v202. I compared its line counts and its counts of "P6-T1q" / "PROPOSED" with the p6-v202 checkout (`agent-a5c73c197c6e218ff`): equal in all three files. That is not a full diff.
- **YAML parses:** not checked (no shell). In the YAML files the edits touch only comments, folded text, two list items and two plain `status` values. Please parse both files after applying.
- **Unchanged:** every abs, rel, horizon, kind, suite, gpu flag and report path. GPU math mode unchanged.

## Things to know before applying
1. **G6.5 will FAIL as "missing" on main** once its list names the two run-path files, until tasks 3 and 4 are merged and their ids frozen (`tests/check.py`, l. 692-698). This follows from T2; the edit marks it.
2. **Brief item 6 (BS12) needs no edit.** v2.01 already reworded it (l. 5515; D-304 (2)).

## How to apply
Exact string replacement, in the order given. Each old text should occur once, except where "ALL" is written with its count. Line numbers are those of v2.02.

---
## A. MERGE_SPEC.md

**A1, l. 1441 (item 1)**
~~~~
OLD
- 2026-12-28 v2.02 **PROPOSED, pending the human's approval; no code before it** (the number after v2.01; a targeted
NEW
- 2026-12-28 v2.02 **in force (D-310, D-311, D-313)** (changed 2026-12-28, P6-T1s; was "PROPOSED, pending the human's
  approval; no code before it") (the number after v2.01; a targeted
~~~~

**A2, l. 1447 (item 1)**
~~~~
OLD
abs 1.0e-12 °C PROPOSED;
NEW
abs 1.0e-12 °C, approved before any result, D-313;
~~~~

**A3, l. 1450 (change log)**
~~~~
OLD
  entry for this pass is proposed in the P6-T1q report.
NEW
  entry for this pass is proposed in the P6-T1q report.
- 2026-12-28 v2.03 (the number after v2.02; wording only, not r3): applies decisions already given, under the human's
  advance approval (D-310); written by P6-T1s (architect), brief
  orchestra/briefs/P6-T1s-architect-v203-decided-wording.md. v2.02 in force (D-310, D-311), temperature_linear's limit
  approved (D-313); VG7 (D-309 T1); two run-path files in G6.5 (D-309 T2); RW2 (D-309 R3); BC1's row order; the two
  retired tests marked (D-308, D-312). v2.03 lists every row. No tolerance number, gate, kind, suite, gpu flag, report
  path or behaviour changed.
~~~~

**A4, l. 5336-5338 (item 1)**
~~~~
OLD
**The rows marked "2026-12-28, P6-T1q" (v2.02: trilinear temperature and
egg development, the human's D-308) are PROPOSED until the human approves them; until then v2.01's text, kept in each
row as "was", is the one in force** (sentence added 2026-12-28, P6-T1q, reason D-308).
NEW
**The rows marked "2026-12-28, P6-T1q" (v2.02: trilinear temperature and
egg development, the human's D-308) are in force (D-310, D-311; temperature_linear's limit: D-313)** (sentence added
2026-12-28, P6-T1q, reason D-308; changed 2026-12-28, P6-T1s; was "are PROPOSED until the human approves them; until
then v2.01's text, kept in each row as "was", is the one in force"). The wording changes of P6-T1s are v2.03, not r3.
~~~~

**A5, l. 5475 (decision coverage)**
~~~~
OLD
| D-308 v_max = 0, mixing off, Wc on, and all numbers | run settings; no row changed (row added 2026-12-28, P6-T1q, reason D-308) |
NEW
| D-308 v_max = 0, mixing off, Wc on, and all numbers | run settings; no row changed (row added 2026-12-28, P6-T1q, reason D-308) |
| D-309 T1, T2 the run-path tests of P6-T2q may capture and join G6.5 | VG7, test map G6.5; gates.yaml G6.5 (row added 2026-12-28, P6-T1s, reason D-309) |
| D-309 R3 a K rounded below 0 counts as 0 | RW2 (row added 2026-12-28, P6-T1s, reason D-309) |
| D-313 the 1.0e-12 °C limit of temperature_linear applies | tolerance table and tolerances.yaml P6.G6.1 temperature_linear (row added 2026-12-28, P6-T1s, reason D-313) |
~~~~

**A6, l. 5538 (items 1 and 5: the `length_feeding_mm` row moves up)**
~~~~
OLD
| `egg_duration_a` | float, h (this row and the four below: added 2026-12-28, P6-T1q, reason D-308; key names PROPOSED) |
NEW
| `length_feeding_mm` | float, mm (row moved before the egg keys, the order of IF5 (6); nothing else changed; 2026-12-28, P6-T1s) | finite, ≥ `length_hatch_mm` | — | GR4, DV1 | Ichthyop's yolk-sac → feeding length |
| `egg_duration_a` | float, h (this row and the four below: added 2026-12-28, P6-T1q, reason D-308; key names in force, D-311) |
~~~~

**A7, l. 5539 (item 1)**
~~~~
OLD
(PROPOSED: only keeps b·T inside exp's range)
NEW
(only keeps b·T inside exp's range; in force, D-311)
~~~~

**A8, l. 5543 (item 5). Delete the whole line, line break included. Apply after A6.**
~~~~
OLD
| `length_feeding_mm` | float, mm | finite, ≥ `length_hatch_mm` | — | GR4, DV1 | Ichthyop's yolk-sac → feeding length |
NEW
(nothing)
~~~~

**A9, l. 5580, TS2 (item 1)**
~~~~
OLD
also in a partial bottom cell: PROPOSED)
NEW
also in a partial bottom cell; in force, D-311)
~~~~

**A10, l. 5680, RW2 (item 4)**
~~~~
OLD
K* ≥ 0 (KZ3, KZ5), so q ≥ 0.
NEW
K* ≥ 0 (KZ3, KZ5), so q ≥ 0. Next to the floor, rounding can make KZ5's K(z*) a hair below 0; a K* < 0.0 is taken as 0.0 before q is formed (sentence added 2026-12-28, P6-T1s, reason D-309 R3).
~~~~

**A11, l. 5788, VG7 (item 2)**
~~~~
OLD
(no production or test run through the run path captures).
NEW
, so a production run never captures. The run-path tests of G6.5, test_g65_run_path_sun.py and test_g65_run_path_kz.py, may capture: a wrapper around `device_step` in their own test code sets the launch's `capture` for the step; no source is changed (changed 2026-12-28, P6-T1s, reason D-309 T1; was "(no production or test run through the run path captures)").
~~~~
The old text is preceded by "`BiologyLaunch.capture = None` "; remove that one space so that the comma follows the backtick.

**A12, l. 5799 and 5801 (item 7). ALL, 2 occurrences**
~~~~
OLD
(row retired 2026-12-28, P6-T1q, reason D-308)
NEW
(row retired 2026-12-28, P6-T1q, reasons D-308, D-312)
~~~~

**A13, l. 5815, test map (item 3; mirrors gates.yaml)**
~~~~
OLD
| G6.5 | P | biogpu (true) | tests/contract/biogpu/test_g65_kernel.py |
NEW
| G6.5 | P | biogpu (true) | tests/contract/biogpu/test_g65_run_path_sun.py (added 2026-12-28, P6-T1s, reason D-309 T2; comes with BUILD task 3) | — (none assigned) | SN2, SN3, DV, BS10, BS12 on the GPU run path | a run through `ParticleSet.execute`, astronomical mode |
| G6.5 | P | biogpu (true) | tests/contract/biogpu/test_g65_run_path_kz.py (added 2026-12-28, P6-T1s, reason D-309 T2; comes with BUILD task 4) | — (none assigned) | RW, KZ, BS10, BS12 on the GPU run path | runs through `ParticleSet.execute`, constant and file Kz |
| G6.5 | P | biogpu (true) | tests/contract/biogpu/test_g65_kernel.py |
~~~~

**A14, l. 5859 (item 1)**
~~~~
OLD
P6-T1q (2026-12-28, reason D-308, PROPOSED)
NEW
P6-T1q (2026-12-28, reason D-308; in force, D-311)
~~~~

**A15, l. 5861 (item 1)**
~~~~
OLD
(abs 1.0e-12 °C, PROPOSED) and egg_development
NEW
(abs 1.0e-12 °C, approved, D-313) and egg_development
~~~~

**A16, l. 5862**
~~~~
OLD
(sentence added 2026-12-28, P6-T1q):
NEW
(sentence added 2026-12-28, P6-T1q). P6-T1s (2026-12-28, reasons D-311, D-313) changes no number and adds or removes no
entry; it changes status words only (sentence added 2026-12-28, P6-T1s):
~~~~

**A17, l. 5866 (item 1)**
~~~~
OLD
**1.0e-12 °C, PROPOSED**
NEW
**1.0e-12 °C** (approved by the human before any result, D-313; changed 2026-12-28, P6-T1s; was "PROPOSED")
~~~~

**A18, l. 6180 (item 1)**
~~~~
OLD
### v2.02 Trilinear temperature and egg development by temperature (D-308); PROPOSED, not r3
NEW
### v2.02 Trilinear temperature and egg development by temperature (D-308); in force (D-310, D-311, D-313), not r3
~~~~

**A19, l. 6183-6184 (item 1)**
~~~~
OLD
**PROPOSED: pending the human's approval, no code
before it.**
NEW
**In force since 2026-12-28 (D-310, D-311; the
1.0e-12 °C limit: D-313)** (changed 2026-12-28, P6-T1s; was "PROPOSED: pending the human's approval, no code before it.").
~~~~

**A20, l. 6202 (item 1)**
~~~~
OLD
(PROPOSED; for the human):**
NEW
(in force, D-309, D-311, D-312, D-313; changed 2026-12-28, P6-T1s; was "PROPOSED; for the human"):**
~~~~

**A21, before l. 6223 (new section)**
~~~~
OLD
(End of the Phase 6 rows: contract v1, approved 2026-12-17 (D-273), with the targeted corrections of P6-T1d (v1.96),
NEW
### v2.03 Decided wording only (D-309 to D-313); not r3

Written 2026-12-28 by the architect (P6-T1s) under the human's advance approval for changes that only apply decisions
already given (D-310). Brief orchestra/briefs/P6-T1s-architect-v203-decided-wording.md. No tolerance number, gate, kind,
suite, gpu flag, report path or behaviour changed. **GPU math mode: unchanged** (fastmath OFF, FMA contraction OFF, the
one shared `bio_exp`; MB1, MB2, MB4).

| Item | Reason | Rows changed |
|---|---|---|
| 1 | D-310, D-311, D-313 | PROPOSED becomes in force: header entry v2.02, status sentence, BC1 (two egg rows), TS2, tolerance table, section v2.02, end marker; gates.yaml; tolerances.yaml ("reason D-308, PROPOSED" now reads "reason D-308, D-311"). temperature_linear: abs 1.0e-12 °C, approved before any result. |
| 2 | D-309 T1 | VG7: production runs never capture; the two run-path tests may. |
| 3 | D-309 T2 | G6.5 lists test_g65_run_path_sun.py and test_g65_run_path_kz.py (gates.yaml, test map). They come with BUILD tasks 3 and 4; until then G6.5 fails as "missing". |
| 4 | D-309 R3 | RW2: a K rounded below 0 is taken as 0.0. |
| 5 | IF5 (6), P6-T1r | BC1: the `length_feeding_mm` row moved before the egg keys; no key, type or refusal changed. |
| 6 | D-298 Q4 | none: BS12 was reworded in v2.01. |
| 7 | D-308, D-312 | test_g61_no_land_value.py and test_g62_no_land_value_run.py marked retired in the test map and gates.yaml. |

(End of the Phase 6 rows: contract v1, approved 2026-12-17 (D-273), with the targeted corrections of P6-T1d (v1.96),
~~~~

**A22, l. 6231-6232 (item 1)**
~~~~
OLD
texts of P6-T1q (v2.02) are PROPOSED, pending the
human's approval (sentence part added 2026-12-28, P6-T1q, reason D-308).
NEW
texts of P6-T1q (v2.02) are in force (D-310,
D-311, D-313) and v2.03 holds the wording changes of P6-T1s (sentence part added 2026-12-28, P6-T1q, reason D-308;
changed 2026-12-28, P6-T1s; was "are PROPOSED, pending the human's approval").
~~~~

---
## B. gates.yaml

**B1, l. 428-429 (item 1)**
~~~~
OLD
reason D-308; PROPOSED, pending the
#               human's approval; MERGE_SPEC v2.02; brief
NEW
reason D-308; in force
#               (D-310, D-311; was PROPOSED, changed 2026-12-28, P6-T1s); MERGE_SPEC v2.02; brief
~~~~

**B2, l. 434 (change log)**
~~~~
OLD
#               DECISIONS D-308 (human); the entry for this pass is proposed in the P6-T1q report.
NEW
#               DECISIONS D-308 (human); the entry for this pass is proposed in the P6-T1q report.
#   2026-12-28  Decided wording only by P6-T1s (architect), reasons D-309 to D-313; MERGE_SPEC v2.03; brief
#               orchestra/briefs/P6-T1s-architect-v203-decided-wording.md. Group P6 only. Test list: G6.5 gains
#               test_g65_run_path_sun.py and test_g65_run_path_kz.py (D-309 T2; they come with BUILD tasks 3 and 4).
#               Notes: v2.02 in force (G6.1, G6.2, G6.5, G6.6); the two retired tests marked (D-308, D-312). No gate,
#               kind, suite, suite flag, heavy flag, gpu flag or report path changed.
~~~~

**B3, l. 1853-1854 (item 7)**
~~~~
OLD
G6.1 and G6.2 list the two new no-land-value tests of D-273 M4 by node id (MERGE_SPEC v1.93
# test map).
NEW
The two no-land-value tests of D-273 M4 are retired (D-308, D-312) and in no list (changed
# 2026-12-28, P6-T1s; was "G6.1 and G6.2 list the two new no-land-value tests of D-273 M4 by node id (MERGE_SPEC v1.93
# test map).").
~~~~

**B4, l. 1866 and 1899 (item 1). ALL, 2 occurrences**
~~~~
OLD
reason D-308; PROPOSED, pending the human)
NEW
reason D-308; in force, D-310, D-311)
~~~~

**B5, l. 1869 (item 7)**
~~~~
OLD
test_g61_no_land_value.py retired (removed from this list)
NEW
test_g61_no_land_value.py retired (D-308, D-312; removed from this list)
~~~~

**B6, l. 1881 (item 7)**
~~~~
OLD
and the new test tests/contract/bio/test_g61_no_land_value.py::
NEW
and the new test (retired, D-308, D-312) tests/contract/bio/test_g61_no_land_value.py::
~~~~

**B7, l. 1903 (item 7)**
~~~~
OLD
test_g62_no_land_value_run.py retired (removed from this list)
NEW
test_g62_no_land_value_run.py retired (D-308, D-312; removed from this list)
~~~~

**B8, l. 1913 (item 7)**
~~~~
OLD
      tests/contract/bio/test_g62_no_land_value_run.py::test_no_land_value_run_coast_bottom (D-273 M4; sentence
NEW
      (retired, D-308, D-312) tests/contract/bio/test_g62_no_land_value_run.py::test_no_land_value_run_coast_bottom (D-273 M4; sentence
~~~~

**B9, l. 1996-1997 (item 3)**
~~~~
OLD
      - tests/contract/biogpu/test_g65_kernel.py
    note: >-
NEW
      - tests/contract/biogpu/test_g65_kernel.py
      # The next two come with BUILD tasks 3 (sun) and 4 (Kz); not on main on 2026-12-28 (P6-T1s, reason D-309 T2).
      - tests/contract/biogpu/test_g65_run_path_sun.py
      - tests/contract/biogpu/test_g65_run_path_kz.py
    note: >-
~~~~

**B10, l. 2022 and 2049 (item 1). ALL, 2 occurrences**
~~~~
OLD
reason D-308, PROPOSED; MERGE_SPEC v2.02:)
NEW
reason D-308, D-311; MERGE_SPEC v2.02:)
~~~~

**B11, l. 2025 (items 2 and 3)**
~~~~
OLD
so bio_length holds minus F.
NEW
so bio_length holds minus F. (Added
      2026-12-28, P6-T1s, reason D-309 T1, T2; MERGE_SPEC v1.93 VG7, v2.03:) the two run-path files test the sun table
      and Kz through ParticleSet.execute and may capture the step's state; they come with BUILD tasks 3 and 4, and until
      then this gate fails as "missing".
~~~~

---
## C. tolerances.yaml (no number touched)

**C1, l. 579-580 (item 1)**
~~~~
OLD
reason D-308; PROPOSED, pending the
#               human's approval; MERGE_SPEC v2.02; brief
NEW
reason D-308; in force
#               (D-310, D-311; was PROPOSED, changed 2026-12-28, P6-T1s); MERGE_SPEC v2.02; brief
~~~~

**C2, l. 582 (item 1)**
~~~~
OLD
(abs 1.0e-12 degC, PROPOSED), G6.2
NEW
(abs 1.0e-12 degC, approved, D-313), G6.2
~~~~

**C3, l. 587 (change log)**
~~~~
OLD
#               pass is proposed in the P6-T1q report.
NEW
#               pass is proposed in the P6-T1q report.
#   2026-12-28  Decided wording only by P6-T1s (architect), reasons D-310 to D-313; MERGE_SPEC v2.03; brief
#               orchestra/briefs/P6-T1s-architect-v203-decided-wording.md. Group P6 only. Status words: v2.02 in force
#               ("reason D-308, PROPOSED" reads "reason D-308, D-311"); G6.1 temperature_linear approved before any
#               result (D-313). No abs, rel or horizon number changed; no entry added or removed; no tests field changed.
~~~~

**C4, l. 5007 (item 1)**
~~~~
OLD
      abs: 1.0e-12      # degC, PROPOSED
NEW
      abs: 1.0e-12      # degC, approved before any result (D-313)
~~~~

**C5, l. 5016-5017 (item 1)**
~~~~
OLD
        that temperature_rule's reference could share with the code.
      status: PROPOSED, pending the human's approval (entry added 2026-12-28, P6-T1q architect, reason D-308, MERGE_SPEC v2.02)
NEW
        that temperature_rule's reference could share with the code.
      status: contract v1, in force (D-310, D-311); abs 1.0e-12 approved by the human before any result, limit and field not to be changed if the test fails (D-313) (entry added 2026-12-28, P6-T1q architect, reason D-308, MERGE_SPEC v2.02; changed 2026-12-28, P6-T1s, was PROPOSED, pending the human's approval)
~~~~

**C6, l. 5021 (item 1)**
~~~~
OLD
reason D-308; PROPOSED): T of the trilinear rule
NEW
reason D-308; in force, D-311): T of the trilinear rule
~~~~

**C7, l. 5124 and 5271 (items 1 and 7). ALL, 2 occurrences**
~~~~
OLD
reason D-308 (PROPOSED, pending the human): the trilinear rule replaces the
NEW
reason D-308 (in force, D-311, D-312): the trilinear rule replaces the
~~~~

**C8, l. 5173-5174 (item 1)**
~~~~
OLD
        gave D(T) and one time step is the human's own criterion, so no new number is needed.
      status: PROPOSED, pending the human's approval (entry added 2026-12-28, P6-T1q architect, reason D-308, MERGE_SPEC v2.02)
NEW
        gave D(T) and one time step is the human's own criterion, so no new number is needed.
      status: contract v1, in force (D-310, D-311) (entry added 2026-12-28, P6-T1q architect, reason D-308, MERGE_SPEC v2.02; changed 2026-12-28, P6-T1s, was PROPOSED, pending the human's approval)
~~~~

**C9, l. 5085, 5216, 5236, 5255, 5578, 5661, 5746 (item 1). ALL, 7 occurrences**
~~~~
OLD
reason D-308, PROPOSED
NEW
reason D-308, D-311
~~~~

**Check after applying:** `grep -n PROPOSED` for 2026-12-28 texts should show only the quoted "was" forms and the v2.03 entries. The older D-199 / D-269 / D-271 marks stay.

---
## Left out (not decided, or not in the brief)
1. **Tolerance entry for the two run-path files.** No decision assigns one, and `cpu_gpu_bitwise`'s `tests` field does not name them. A13 says "none assigned".
2. **BO8 (l. 5729)** still says "water cells only, TS2", and its test idea names the two retired entries. It is neither a gate nor a test map, so I left it.
3. **tolerances.yaml P6 block comment (l. 4980-4981)** still says temperature is sampled from water cells only and that the two retired entries were added for it. Same reason.
4. **R1 (constant Kz at full strength at the sea floor)** is not in the brief. RW3 already says it. RW4's "constant mode ... W points of KZ4" can still be read as K = 0 at the floor, the reading the old test helper used. One clarifying sentence would settle it at a later edit.

## Proposed DECISIONS.md entry (conductor's to number and record)
"MERGE_SPEC v2.03 (P6-T1s; carries out D-309 T1, T2, R3, D-310 to D-313; no new decision). v2.02 marked in force; temperature_linear abs 1.0e-12 degC marked approved before any result; VG7, RW2, BC1's row order, G6.5's list (two files that come with tasks 3 and 4), retired tests marked. BS12 needed no edit (v2.01). No number, kind, suite, flag or behaviour changed."

Guard check: no refusals; read-only tools only.

Cost: 254,716 tokens, 68 tool uses, 256.6 s.
