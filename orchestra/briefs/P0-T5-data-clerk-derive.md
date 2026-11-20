# P0-T5 Produce derived data — data-clerk (haiku, low)
Goal: produce ~/data/derived/p0/ (MERGE_SPEC section 6: mesh, forcing m31 + w10, piece, PROVENANCE.json, MANIFEST.sha256)
by running the merged tools/ scripts exactly as listed below, through /mnt/t/Parcels-kelp/parcels-gpu/orchestra/bin/run.
Write new files only under ~/data/derived/p0/; never overwrite or delete; stop and report if a target exists or a
command fails (a script failure is reported, not fixed). Record each command, its exit code and run time.
Commands: <filled in by the conductor from the P0-T3 report after merge>.
Afterwards: list every output file with size, and confirm MANIFEST.sha256 and PROVENANCE.json exist.
Guard note: literal absolute paths in every command (no shell variables, no ~ in write targets).
Files to read: this brief; tools/ (merged); ~/data/raw/README.md. Files you may write: ~/data/derived/p0/**.
Tests: none run by you; the conductor then runs suites data and mesh.
Attempt budget: 2.  Dependencies: P0-T3 merged into main.
Out of scope: editing scripts. Report: final message -> orchestra/reports/P0-T5-data-clerk.md.
