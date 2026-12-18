# P6-O4c — oracle-keeper: re-check F-OFF r2 under F1 (no rerun), PROVENANCE.md, copy the four fixtures to golden

Read orchestra/briefs/_phase6.md first (rules, guard rule, the D-267 and D-273 M5 exceptions). EVERY Python command goes
through orchestra/bin/run (or run-oracle). Never plain python3, never `sed -i`, no heredoc scripts. Never mv, rm or
overwrite an existing output. If the guard refuses something, stop that item, log it, and report.

## Goal
The human approved F1 and F2 (D-281) and the golden move (D-276 Q7). The contract is v1.98 on main: MERGE_SPEC BS14 (2),
VG5a (b), (c)(4), (d), (f), as written by P6-T1i.
1. **Re-check F-OFF r2 WITHOUT rerunning** (~/data/staging/p6/biology_off_r2/, attempt 1 of P6-O4b, built at b823e362).
   - Align the checker to the v1.98 text. Write a new file, oracle/p6/p6_off_r2_check_v198.py; do not edit the
     committed p6_off_r2_check.py. The alignment:
     - `_w_record_kernel` launch counts equal up to one trailing lookahead record (as RT8);
     - the diagnostic `builds` member is excluded from the rerun bit-identity;
     - all particle values stay bitwise, and every other kernel count stays exact;
     - the ring list excludes the elements holding S7's ring starts (F2): 711 − 3 = 708 on this mesh (the "702" in
       earlier texts was a slip, D-283); confirm 708 from release.npz / PROVENANCE.json.
   - Change nothing else in the checks. Run it and write its log as a NEW file `selfcheck_v198.txt`; keep the old
     selfcheck.txt. Then update PROVENANCE.json (`selfchecks_all_pass`, plus a `selfcheck_history` entry naming both
     logs and the reason D-281 F1) and write PROVENANCE.md.
   - Every check must PASS. If one fails, stop: do not copy F-OFF, and report it.
2. **Copy, never move,** to `~/data/golden/p6/`, keeping the staging folder names so the tests switch with one
   constant:
   - `sun/` (F-SUN);
   - `kz/` (F-KZ);
   - `temperature_r2/` (F-T r2);
   - `biology_off_r2/` (F-OFF r2, only if step 1 passed).

   Do not copy the superseded `temperature/` or `biology_off/`. Staging stays as it is; nothing is deleted.
   - After copying, verify that the sha256 of every file in golden equals its staging source, and that each
     PROVENANCE file's listed sha256 values match. Write `~/data/golden/p6/PROVENANCE.md`: an index of the four
     fixtures, their source staging folders, the builder commits and task reports, and the approval (D-276 Q7,
     D-281).
   - Do NOT run `verify_manifests.py freeze golden` and do NOT chattr. Both are the human's, in the morning.

## Files to read
- MERGE_SPEC.md BS14 and VG5a, as edited by P6-T1i (search "| VG5a", "| BS14").
- orchestra/reports/P6-O4-oracle-keeper.md (P6-O4b section).
- oracle/p6/p6_off_r2_check.py.
- The four staging PROVENANCE files.

## Files you may write
- oracle/p6/p6_off_r2_check_v198.py (new).
- ~/data/staging/p6/biology_off_r2/selfcheck_v198.txt, PROVENANCE.json, PROVENANCE.md.
- ~/data/golden/p6/ (new; copies + PROVENANCE.md index).

## Tests / budget / dependencies / out of scope
- Every v1.98 self-check must PASS. Budget: 2 checker runs.
- Dependencies: main at the v1.98 commit (P6-T1i).
- Out of scope: any rerun of F-OFF, manifests, freezing, chattr, tests, contract questions (stop and report).

## Report path
Final message; the conductor saves it as orchestra/reports/P6-O4-oracle-keeper.md (P6-O4c section). It contains:
- each check and its result;
- the golden file list with sizes and sha256 (or per-folder sha256 lists, summarised);
- the copy verification result;
- any guard log.
