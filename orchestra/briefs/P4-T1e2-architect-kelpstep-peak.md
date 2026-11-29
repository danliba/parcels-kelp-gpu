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
- **Clarifications (D-054, conductor-approved; each dated "2026-11-29, P4-T1e2, clarification (D-054)")**, from
  orchestra/reports/P4-T1e-architect.md:
  a. Issue 2 (shim timing), in v1.47 DM7: every process that compiles a CUDA kernel imports `parcels.gpu.cuda`
     (which applies the shim) before its first kernel compile.
     - The gpu suite's conftest imports `parcels.gpu.cuda` at module level. It imports numpy only and creates no
       context, so CX2 / CX4 hold.
     - GPU tests that build scratch kernels (FK9 / FK11 self-tests, HD3, AS4) rely on that conftest.
     - Standalone scripts (bench/, smoke scripts) import it first.
     - This follows D-110's intent ("before numba.cuda is imported") and adds no number, gate or expected outcome. If
       you judge it is more than a clarification, do not write it; report why.
  b. v1.61 BR6 (:2632), "D-102: swap 3 GiB until the human's WSL restart": now 10 GB RAM + 8 GiB swap (D-107).
  c. v1.56 status cells for N9-1 and PHASE-P3 8 (:2496, :2499): add D-109's closure.
  d. N9 test-idea cell (:2673) and v1.66 BUILD split (:2775): the report path orchestra/perf/P4-P0-n91-profile.md
     becomes orchestra/reports/P4-P0-perf-runner.md ("was: ...").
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
