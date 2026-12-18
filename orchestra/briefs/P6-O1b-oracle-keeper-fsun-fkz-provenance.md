# P6-O1b — oracle-keeper: PROVENANCE for F-SUN and F-KZ in golden (and staging) before the lock (D-286)

Read orchestra/briefs/_phase6.md first (rules; guard; D-267 / D-273 M5 exceptions; D-285 mismatch rule). EVERY Python
command goes through orchestra/bin/run or run-oracle. Never plain python3, never `sed -i`, no heredoc scripts. Never mv,
rm or overwrite an existing data file.

## Goal
The human is about to lock ~/data/golden/p6 (chattr). F-SUN (sun/) and F-KZ (kz/) carry no provenance file, unlike
F-T r2 and F-OFF r2. Add, in BOTH ~/data/golden/p6/<f>/ and ~/data/staging/p6/<f>/ (identical bytes), a PROVENANCE.json
and a PROVENANCE.md for sun/ and kz/, in the style of temperature_r2/PROVENANCE.json. Include:
- builder task P6-O1;
- builder commit cef57ead and the script paths with their sha256 at that commit (`git show cef57ead:<path> | sha256sum`
  is fine);
- the exact command (`orchestra/bin/run python <script> --out <dir>`);
- environment versions (python, numpy, netCDF4 / xarray as used);
- every file's name, size and sha256 (from golden; must equal staging);
- the method facts from orchestra/reports/P6-O1-oracle-keeper.md:
  - F-SUN: formula source, conventions, points, dates, zeniths;
  - F-KZ: variable / dims / _FillValue, profiles, defects, W depths, no floor point;
- the self-check results;
- the approvals: D-276 Q7, D-286.

**Reproduction check:**
- Rerun both scripts from a detached worktree at cef57ead into the scratchpad
  (/tmp/claude-1000/s/548635848665/scratchpad/p6o1b/).
- Compare every file's sha256 with golden and record the result per file in PROVENANCE.json.
- If a file differs, do not touch golden: record it and report. Explain the cause if you can (e.g. netCDF metadata
  timestamps).

**Index:** append the two new files to ~/data/golden/p6/PROVENANCE.md (your file, from P6-O4c; appending is allowed).
Then the golden and staging copies of sun/ and kz/ must again be identical; verify it.

## Files you may write
- New PROVENANCE.json / PROVENANCE.md in golden and staging sun/ and kz/.
- ~/data/golden/p6/PROVENANCE.md (append only).
- The scratchpad.
- A detached worktree under ~/bench-runs/p6-o1b/.

## Tests / budget / dependencies / out of scope
- Budget: 1 reproduction run per script.
- Dependencies: main at 80393581 or later.
- Out of scope: changing any existing data file, manifests, freeze, chattr, tests, contract questions (stop and
  report).

## Report path
Final message; the conductor saves it as orchestra/reports/P6-O1-oracle-keeper.md (P6-O1b section). It contains:
- the files written, with sizes and sha256;
- the reproduction result per file;
- the index update;
- any guard log.
