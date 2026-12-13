# P5X-1c — integration-engineer — TM2 night-window check + Windows Automatic Maintenance log (D-234 (3))

**Goal.** All four real TM2 excursions (gpu 294, 295, 296, 368) happened between 00:30 and 01:46 UTC = 01:30-02:46
machine time (CET); none in daytime runs (P5X-1b, 10 runs, max ratio 0.961). Test whether the excursion appears in that
window and whether it coincides with Windows Automatic Maintenance (default start 02:00 local) or another host-side
activity. Measurement only: no change to src/, tests/, contracts, Windows settings, scheduled tasks, or anything
outside the evidence directory. Do NOT change, start or stop any Windows task or maintenance setting (read only).

**When.** The conductor spawns you at about 01:15 CET (00:15 UTC). Measure from ~01:20 to ~03:00 CET: back-to-back
instrumented GS1 runs (P5X-1b's `clean` mode, which keeps G4.5's own host_s; reuse
/home/danliba/bench-runs/p5x1b-evidence/gs1_instr2.py and run_one.py, copies in the new directory), each with the
nvidia-smi log at 200 ms, until ~03:00 CET or 25 runs, whichever comes first. One at a time under
`orchestra/bin/lock.py gpu`. Nothing else runs on the machine then (the conductor keeps it free).

**Windows side (read only, via WSL interop `powershell.exe -NoProfile -Command ...`, one command per Bash call).**
Before the first run: the Automatic Maintenance schedule (e.g. registry
HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Schedule\Maintenance: Activation Boundary, MaintenanceDisabled;
read with Get-ItemProperty), power plan, and the list of scheduled tasks whose next run time falls in 00:30-03:30
local (Get-ScheduledTask | Get-ScheduledTaskInfo). During / after the window: maintenance and task activity with
timestamps, e.g. Get-WinEvent on Microsoft-Windows-TaskScheduler/Operational (task start / stop events 100, 102,
200, 201) and System log entries in the window; Windows Update / Defender scan activity if visible; and a per-minute
sample of the top CPU / disk processes on the Windows side (Get-Process or Get-Counter) written to a CSV. If a query
needs admin rights or is refused, record that and continue with the others; never elevate.

**Analysis.** Per run: the ratio distribution of the exposed launches (last gather chunk of each d2h) and of the
tight-bracket ratios; any launch with ratio >= 1.0 and the time-aligned nvidia-smi sample, Windows task / maintenance
events and top processes within ±60 s. Verdict: excursion reproduced yes / no; if yes, does it coincide with
maintenance or a named task (which, when), or with something else.

**Files you may write.** Only under /home/danliba/bench-runs/p5x1c-evidence/ (create it). Nothing in the repo; no
commit.

**Rules.** Python only via orchestra/bin/run; files with the Write tool; ONE simple command per Bash call (no heredocs,
pipes, `&&`, `cd`; absolute paths); read files with the Read tool. Stop every process you start (nvidia-smi loggers,
samplers). A refused command: stop that line of work and report; do not rephrase. Final message: section 8 report with
evidence paths, the maintenance schedule found, the per-run table, every ratio >= 0.99 with its aligned context, and
the verdict. Saved by the conductor as orchestra/reports/P5X-1c-integration-engineer.md.

**Budget.** One measurement window (≤ 25 runs, ≤ 1 h 45 min GPU). **Out of scope.** Any change on the Windows side
(the human moves maintenance himself if it is the cause), any code / test / contract change.

**CANCELLED (D-240, 2026-12-13).** Not run. Rule kept instead: no timing benchmarks or gate runs 01:30-03:00 CET; a
future TM2 failure is first checked for overlap with that window.
