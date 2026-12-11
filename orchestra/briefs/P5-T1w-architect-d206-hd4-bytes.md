# P5-T1w — architect (opus, high) — D-206 PW3 note; HD4 / BL5 `h2d:lifetime` bytes (proposal)

**Status.** Spawn after P5-T4k2's tests freeze is committed. Main checkout; do not commit.
1. D-206 (human, approved): v1.76 PW3 dated note: before every P5-B3 / tuning merge (PW10, the built-in lifetime,
   PW9, PW6, PW4, PW7) the D-196 layout (c) coastal identity check (100,000 F-B starts, 10 days, candidate vs the
   4e8eb57e reference run, kelp_state days 1 / 10 and output rows bitwise per particle_id, bench/identity_case2.py)
   must pass, in addition to PW3's gate sets (G5.7 now a normal gate) and P5b after the lifetime (D-203). Point to it
   from the v1.79 BUILD placement sentence that names D-196 for BL and PW10. Old text kept as "was".
2. PROPOSAL ONLY (contract question; pending human): P5-T4k found that v1.47 HD4's `h2d:lifetime` entry ("slot_state
   1 B per retired slot plus the DS3 launch list") and v1.79 BL5's test idea ("slot_state bytes == the retired count")
   disagree on what the counted bytes are. Read HD2 / HD4 / DS3 / BL5 / the P5b.G4.2d sync_points tolerance row and the
   test tests/contract/stream/test_g42d_builtin_lifetime_gpu.py (read only; it asserts count == retired and
   (bytes − retired) ≥ 0 and divisible by 4). Write an OPEN-116 row with options (e.g. (a) HD4's reading: bytes = retired
   + 4 · launch-list length; (b) BL5's: launch list counted under another key; (c) other) and your recommendation,
   marked "pending human". Change no approved row's rule for it.
3. Also in OPEN-116 or a sibling note, only if trivially consistent: P5-T1v's "Out of scope, noticed" items (C3
   defaults list lacking lifetime_s; PW9 "Rules" pointer to PW3's D-203 note; BL7 / CK7 checkpoint format version per
   CK9 precedent; BL5 / BL6 h2d:lifetime vs U6 upload with user kernels) — list each as proposed / pending human.
No number, tolerance, gate, kind, suite or test change. gates.yaml / tolerances.yaml: change-log comments only if needed.
**Files to read.** this brief; DECISIONS D-196, D-203, D-205, D-206 (grep "^## D-"); orchestra/reports/P5-T1v-architect.md;
orchestra/reports/P5-T4k-test-engineer.md; MERGE_SPEC rows named above.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md (and change-log comments in the two YAML files).
**Attempt budget.** 1 pass. **Out of scope.** stub, tests, decisions not listed.
**Report.** Final message = section 8 report (rows edited with lines, OPEN-116 text, recommendations). Saved as
orchestra/reports/P5-T1w-architect.md.
