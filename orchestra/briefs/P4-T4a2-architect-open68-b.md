# P4-T4a2 — architect (opus, high) — write OPEN-68 (b) (D-118)

**Goal.** Carry out the human's decision D-118 (OPEN-68 option (b)) exactly. Date each change "2026-11-29, P4-T4a2,
OPEN-68 (b), D-118" and keep the old text visible.
1. **OPEN-68 row (MERGE_SPEC :2598).** Resolution: "decided (b), human 2026-11-29 (D-118)". Update the status
   sentence (:62-63).
2. **RT3.** Unchanged behaviour: the lookahead continues across `execute` call boundaries. Rewrite the test idea:
   - the GPU load order (`PrefetchStats.loads`) equals F-C records/order.json `records_in_build_order` for the
     cycle-forward and the backward run, optionally followed by exactly RT3's one next record;
   - the CPU side is read from that fixture, not from `kelp_record_builds` (whose keys are ascending).
   Add a pointer to OPEN-68 / D-118 in the row.
3. **RT6.** State the setup order of the two cold loads: idx_a, then idx_b.
4. **RT8.** Its "{record: 1} on both builds" test allows exactly RT3's one extra next record, with count 1, on the GPU
   build.
5. **`PrefetchStats.loads`.**
   - Add the field at the END of the dataclass in /home/danliba/parcels-gpu/src/parcels/gpu/device/interfaces.py:152:
     `loads: tuple[int, ...]`, the record load order of this set, setup loads first. Use the same default and frozen
     conventions as the other fields (follow the existing fields; invent nothing).
   - Update the class docstring, the module change log, SR8's field list (:2735), and HD4 / v1.64 wherever the field
     list is quoted.
   - The stub must still import without numba.cuda (DM6, CX1).
6. **Clarification (D-054, part of D-118 (5)).** v1.65 (8) wording: records/order.json is "the CPU record build order
   (insertion order of the run's record builds)", RT3's reference. F-C itself does not change (the file exists and is
   frozen).
Change-log line in MERGE_SPEC: "P4-T4a2, reason D-118". If an item needs anything D-118 does not determine (e.g. how
`loads` behaves on resume), do not invent it: write the minimal reading that follows from RT3 / RT6 / RD rows, or
report it as a question.

**Files to read.** DECISIONS D-115, D-116, D-118; orchestra/reports/P4-T4a-architect.md; MERGE_SPEC OPEN-68 (:2598),
RT3, RT6, RT8 (grep "| RT3 |" etc.), HD4, SR8, v1.64, v1.65 (8), RD1-RD5 (only for the resume question);
src/parcels/gpu/device/interfaces.py.

**Files you may write.** /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md;
/home/danliba/parcels-gpu/src/parcels/gpu/device/interfaces.py; /home/danliba/parcels-gpu/orchestra/DECISIONS.md
(append only, if your practice requires it). Not gates.yaml, tolerances.yaml or tests.

**Tests that must pass.** None run (no Bash). The conductor checks the stub's AST and import. A test-engineer task
(P4-T4b) is working in this checkout on tests/ in parallel: do not touch tests/.
**Attempt budget.** One session. **Dependencies.** P4-T4a (uncommitted; keep it). **Out of scope.** Everything else.

**Report.** Final message (section 8 template): file:line before/after for each item.
