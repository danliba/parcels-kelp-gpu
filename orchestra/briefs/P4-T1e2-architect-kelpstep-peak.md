# P4-T1e2 — architect (opus, high) — kelpstep suite peak entry to the measured ~8.2 GB (D-111)

**Goal.** Carry out D-111 (human) in gates.yaml `suites.kelpstep`. This is the one item P4-T1e was told not to touch.
- `peak_rss_gb: 3.3` becomes `8.2`.
- The note becomes the measured peak: about 8.2 GB on the 10 GB RAM + 8 GiB swap host (P4-P0, D-109).
  - Values: 08e5e565 cold 8160.5 MB / warm 8082.4 MB; a19d7c4a cold 8049.3 MB / warm 8072.7 MB.
  - Results files: ~/.orchestra-results/kelpstep/20261129T131313693432Z-08e5e56528-HEAD.json (cold, 08e5e565).
  - Keep the Phase 2 OOM history (P2-AUDIT A6-2).
  - Add the dated amendment "2026-11-29, P4-T1e2, D-111", keeping the old value visible ("was: 3.3 GB on the
    7.9 GB VM").
- `heavy: true` stays. Nothing else in gates.yaml changes.
- If P4-T1e reported this entry under "Contract issues", that issue is resolved by this pass.
- If MERGE_SPEC quotes the kelpstep 3.3 GB figure as a current description (grep "3.3 GB"), amend it the same way.
  Leave historical records (change logs, dated decisions) as they are.
- Change-log line "P4-T1e2, reason D-111" in MERGE_SPEC's change log and in gates.yaml's header, as your usual practice.

**Files to read.** orchestra/DECISIONS.md D-109, D-111; orchestra/reports/P4-P0-perf-runner.md;
orchestra/reports/P4-T1e-architect.md (if saved; else the conductor's summary); gates.yaml `suites:` block;
MERGE_SPEC.md v1.37 MP1 (grep "| MP1 |").

**Files you may write.** /home/danliba/parcels-gpu/orchestra/contracts/gates.yaml and
/home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md.

**Tests that must pass.** None run (no Bash). gates.yaml must stay valid YAML (the conductor parses it). No gate,
tolerance, test id, suite list or heavy flag change.
**Attempt budget.** One session. **Dependencies.** P4-T1e (uncommitted in the main checkout; keep it).
**Out of scope.** Everything else.

**Report.** Final message (section 8 template): file:line, before/after.
