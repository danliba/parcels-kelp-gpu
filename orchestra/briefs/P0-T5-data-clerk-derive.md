# P0-T5 Produce derived data — data-clerk (haiku, low)
Goal: produce /home/danliba/data/derived/p0/ (MERGE_SPEC section 6) by running the merged tools/ scripts (main 9be2dd8b)
exactly as listed, from the main checkout /mnt/t/Parcels-kelp/parcels-gpu. Write new files only under
/home/danliba/data/derived/p0/; never overwrite or delete; stop and report if a target exists or a command fails
(report, do not fix). Record each command, its exit code and its wall time.

Commands (in this order; the working directory is /mnt/t/Parcels-kelp/parcels-gpu for all of them):
0. Before anything: `ls -la /home/danliba/data/derived/` (p0/ must not exist or must be empty) and
   `git -C /mnt/t/Parcels-kelp/parcels-gpu status --short tools/` (must print nothing; otherwise stop).
1. `sha256sum /home/danliba/data/raw/*.nc /home/danliba/data/raw/Fix_W.ipynb` and compare every hash with the table in
   /home/danliba/data/raw/README.md; any difference: stop and report it (D-017).
2. `/mnt/t/Parcels-kelp/parcels-gpu/orchestra/bin/run python tools/make_kelp_mesh.py --out /home/danliba/data/derived/p0`
3. `/mnt/t/Parcels-kelp/parcels-gpu/orchestra/bin/run python tools/crop_glorys.py --out /home/danliba/data/derived/p0`
4. `/mnt/t/Parcels-kelp/parcels-gpu/orchestra/bin/run python tools/make_piece.py --out /home/danliba/data/derived/p0`
5. `/mnt/t/Parcels-kelp/parcels-gpu/orchestra/bin/run python tools/p0_provenance.py --out /home/danliba/data/derived/p0`
6. `find /home/danliba/data/derived/p0 -type f -exec ls -l {} +` and `du -sh /home/danliba/data/derived/p0`
   (expected: ~5.8 GB, 15 data files + PROVENANCE.json + MANIFEST.sha256; mesh ~30 MB, piece ~3.4 MB).
Guard note: use the commands literally (absolute paths, no shell variables, no ~ in write targets).
Files to read: this brief; /home/danliba/data/raw/README.md. Files you may write: /home/danliba/data/derived/p0/**.
Tests: none run by you; the conductor runs suites data and mesh afterwards.
Attempt budget: 2.  Dependencies: P0-T3 merged (9be2dd8b).
Out of scope: editing scripts or any file outside derived/p0. Report: final message -> orchestra/reports/P0-T5-data-clerk.md
with the command table (command, exit code, time), the hash comparison result and the file list with sizes.
