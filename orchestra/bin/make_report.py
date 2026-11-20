#!/usr/bin/env python3
"""Generate the factual part of a phase report (ORCHESTRA.md section 8).

  orchestra/bin/run python orchestra/bin/make_report.py P1

Writes orchestra/reports/PHASE-P1.generated.md: gate table from the latest ~/.orchestra-results/gates-P1-*.json,
attempts per task from ~/.orchestra-results/attempts.jsonl, and the list of task and audit reports. Numbers are
copied by code, never by an agent. The conductor writes the prose sections in PHASE-P1.md and
includes this file.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

MAIN = Path(subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, check=True).stdout.strip()).parent


def main(phase: str) -> int:
    res = Path(os.environ.get("ORCHESTRA_RESULTS", Path.home() / ".orchestra-results"))
    gates_files = sorted(res.glob(f"gates-{phase}-*.json"), key=lambda p: p.stat().st_mtime)
    lines = [f"# {phase}: generated facts", ""]
    if gates_files:
        g = json.loads(gates_files[-1].read_text())
        lines += [f"Gate run: commit {g['commit']} on {g['branch']}{' (dirty)' if g['dirty'] else ''}", "",
                  "| Gate | Kind | Result | Evidence |", "|---|---|---|---|"]
        for r in g["gates"]:
            ev = r["evidence"]
            if r.get("failing"):
                ev += f"; failing: {', '.join(r['failing'][:5])}"
            if r.get("missing"):
                ev += f"; missing: {', '.join(r['missing'][:5])}"
            lines.append(f"| {r['gate']} | {r['kind']} | {r['result']} | {ev} |")
    else:
        lines.append(f"No gate results for {phase} yet (run check.py gates {phase}).")
    lines += ["", "## Attempts per task", "", "| Task | Runs | Failed runs | Distinct failure signatures | Last result |",
              "|---|---|---|---|---|"]
    att = res / "attempts.jsonl"
    per = defaultdict(list)
    if att.exists():
        for line in att.read_text().splitlines():
            r = json.loads(line)
            if r["task"] and r["task"].startswith(phase + "-"):
                per[r["task"]].append(r)
    for task, rs in sorted(per.items()):
        fails = [r for r in rs if not r["passed"]]
        sigs = {r["signature"] for r in fails}
        lines.append(f"| {task} | {len(rs)} | {len(fails)} | {len(sigs)} | {'PASS' if rs[-1]['passed'] else 'FAIL'} |")
    reports = sorted((MAIN / "orchestra" / "reports").glob(f"{phase}-*.md"))
    lines += ["", "## Reports", ""] + [f"- {p.relative_to(MAIN)}" for p in reports]
    out = MAIN / "orchestra" / "reports" / f"PHASE-{phase}.generated.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(f"written {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) if len(sys.argv) > 1 else print(__doc__) or 2)
