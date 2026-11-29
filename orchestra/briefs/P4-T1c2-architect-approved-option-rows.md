# P4-T1c2 — architect (opus, high) — write the approved options' consequences into their rows (D-104)

**Goal.** The human approved OPEN-50, 52, 53, 56, 57 option (a) (D-104). Each option's text names an amendment to an
earlier approved row that is not yet written there (P4-T1c report, contract issue 1). Write exactly these, as dated
amendments "2026-11-29, P4-T1c2, OPEN-5x (a), D-104", keeping the old text visible (struck or "was: ..."):
1. v1.19 B3: the record size per OPEN-53 (a): w float64 on the device, 88 -> 117.5 MB per record, 352 -> 470 MB at
   depth 4 (numbers exactly as OPEN-53's consequence cell and v1.50 RT1 state them; if they disagree, stop and report).
2. v1.17 M2 test idea (2): read as the scan twin per OPEN-52 (a) (v1.48 / compile_scan_twin), not the PTX of every
   parity-path kernel.
3. v1.34 CK9: pointer to the `build` meta key (OPEN-56 (a), v1.54 RD3). v1.34 CK11: pointer to step (1b)
   (OPEN-57 (a), v1.54 / gate P4a G3.3a).
4. v1.25 C6 and v1.39 O7: the `device=` field pointer per OPEN-50 (a).
Only these rows. Use the wording of the OPEN rows' consequence cells and the v1.47-v1.66 rows they point to; invent
nothing. Change-log line "P4-T1c2, reason D-104" in MERGE_SPEC's change log (and in a YAML header only if you edit
that file; you should not need to).

**Files to read.** orchestra/DECISIONS.md D-104; orchestra/reports/P4-T1c-architect.md; MERGE_SPEC.md v1.46 OPEN-50,
52, 53, 56, 57 rows, v1.17, v1.19, v1.25, v1.34, v1.39, v1.47, v1.48, v1.50 RT1, v1.54.

**Files you may write.** /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md only.

**Contract sections.** As above. **Tests that must pass.** None run (no Bash); no tolerance, gate, test path,
signature or name list changes. **Attempt budget.** One session. **Dependencies.** P4-T1c (uncommitted; keep it).
**Out of scope.** Anything else; if an amendment is not fully determined by the approved option's text, do not write
it: report it as an open question.

**Report.** Final message (section 8 template): each amendment with file:line and the before/after text.
