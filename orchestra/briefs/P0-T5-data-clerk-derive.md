# P0-T5 Produce derived data — data-clerk (haiku, low)
Goal: produce the 10-day crop (records 0-10, 2013-10-01..10-11, D-002) and the derived mesh: run the merged tools/ scripts exactly as given below (commands filled in by the conductor from the P0-T3
report), writing new files only under ~/data/derived/p0/. Record sha256 of all raw inputs and outputs and a
provenance.json per file (command, script commit, inputs). Never overwrite or delete; stop if a target exists.
Commands: <filled in after P0-T3 merge>.
Files to read: _common.md; tools/ (merged); ~/data/raw.  Files you may write: ~/data/derived/p0/**.
Tests that must pass: none run by you; conductor then runs suites `data` and `mesh`.
Attempt budget: 2 (a script failure is reported, not fixed).  Dependencies: P0-T3 merged.
Out of scope: editing scripts. Report path: orchestra/reports/P0-T5-data-clerk.md.
