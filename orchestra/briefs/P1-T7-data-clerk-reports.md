# P1-T7 Run the G1.3 and G1.5 report scripts — data-clerk (haiku, low), main checkout
Goal: run the two merged report scripts exactly as listed, from /home/danliba/parcels-gpu, writing new files only under
/home/danliba/data/derived/p1/reports/.
Commands (in this order):
1. `git -C /home/danliba/parcels-gpu status --short tools/` (must print nothing; otherwise stop) and
   `git -C /home/danliba/parcels-gpu log --oneline -1` (record it).
2. `mkdir -p /home/danliba/data/derived/p1/reports` (if the directory already holds P1-G1.3* or P1-G1.5* files, stop).
3. `/home/danliba/parcels-gpu/orchestra/bin/run python tools/report_g13_w.py --out /home/danliba/data/derived/p1/reports`
4. `/home/danliba/parcels-gpu/orchestra/bin/run python tools/report_g15_mercator.py --out /home/danliba/data/derived/p1/reports`
5. `sha256sum /home/danliba/data/derived/p1/reports/*` and `ls -l /home/danliba/data/derived/p1/reports`
Report: exit codes, runtimes, the file list with sizes and sha256, the "verdict" line of P1-G1.5-mercator.md and the
first 40 lines of P1-G1.3-w-comparison.md. Do not edit or delete anything; do not run anything else.
Files you may write: new files under /home/danliba/data/derived/p1/reports/ only (made by the scripts).
Attempt budget: 1 run per script (on failure report the error, do not retry). Dependencies: P1-T6 merged (1f5a2653).
Report path: final message -> orchestra/reports/P1-T7-data-clerk.md.
