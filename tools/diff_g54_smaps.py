"""Diff two smaps_dayNN.json.gz dumps of tools/measure_g54_rss.py: mappings (matched by start address) whose Rss changed, and new / gone mappings.
    python tools/diff_g54_smaps.py DIR/smaps_day12.json.gz DIR/smaps_day32.json.gz
"""
import gzip
import json
import sys

a, b = (({m["start"]: m for m in json.load(gzip.open(p, "rt"))}) for p in sys.argv[1:3])
ch = []
for s, m in b.items():
    o = a.get(s)
    d = m["rss"] - (o["rss"] if o else 0)
    if d:
        ch.append((d, s, m, o is None))
gone = [(-o["rss"], s, o) for s, o in a.items() if s not in b and o["rss"]]
tot = collections = 0
for d, s, m, new in sorted(ch, reverse=True)[:15] + sorted(ch)[:5]:
    print(f"{d / 1024:+9.2f} MB {'NEW ' if new else '    '}{m['cls']:12s} {s:#x} size={(m['end'] - m['start']) / 1048576:8.1f} MB rss={m['rss'] / 1024:8.1f} {m['perms']} {m['path']}")
print(f"net change over matched/new: {sum(c[0] for c in ch) / 1024:+.2f} MB; gone: {sum(g[0] for g in gone) / 1024:+.2f} MB ({len(gone)} maps); {len(ch)} changed")
