# P1-A Phase 1 audit — gate-auditor (opus, high, maxTurns 120)
Goal: independent audit of Phase 1 (ORCHESTRA.md section 8 "Audit report") at the Phase 1 head, written to
/home/danliba/parcels-gpu/orchestra/reports/P1-AUDIT.md. Verdict PASS / PASS-WITH-ISSUES (each issue blocker / major /
minor, with evidence file:line or results id) / FAIL.
TURN DISCIPLINE: within your first 3 turns Write P1-AUDIT.md with the checklist skeleton ("in progress" per item); after
each item Write the whole file again with that item filled in. Prefer one read-only script that checks several things.
Keep the last 4 turns for the verdict.
Inputs (only these; no conversation): phase diff `git diff gate-P0..HEAD` (30 commits; code in src/parcels/kelp/,
src/parcels/gpu/, tools/report_g13_w.py, tools/report_g15_mercator.py, oracle/fixture_*.py; tests in tests/check.py,
tests/contract/{conversion,wfield,harness/test_g01_results_written.py,p1lib.py,expected_ids/}); contract
orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; orchestra/DECISIONS.md D-025..D-046; task reports
orchestra/reports/P1-*.md; results ~/.orchestra-results/{harness,data,mesh,conversion,wfield}/ and attempts.jsonl;
manifests (tests/MANIFEST.sha256, tests/golden/MANIFEST.sha256, orchestra/bin/INFRA.sha256); fixtures
~/data/golden/p1/ (PROVENANCE.json); report-gate outputs ~/data/derived/p1/reports/.
Checklist:
1. Contract compliance per item: the implementation (parcels.kelp._conversion, parcels.gpu._wfield) against MERGE_SPEC
   v1.1-v1.9 (index mapping, velocity location, vertical, units, W1-W8, partial cells P1-P6, land decoding L1-L4 incl.
   the D-046 north-edge rule, interfaces binding v1.8, no `import kelp`). Seam rows v1.11-v1.21 are not implemented yet:
   check only that nothing in Phase 1 code contradicts them.
2. Tests can fail and exercise their claims: stub-failure records (P1-T3, P1-T3b reports and results files at
   f1eddeef/0c33f9e3/408b9748 dirty), P1-T0's old-check.py failure record; do the tests check what tolerances.yaml P1 says
   (full raster, exactness, subsets reported, true floor over 4 combinations, Fix_W as written)? Any test that would
   pass with a plausible wrong implementation?
3. Manifests and edit history: `python3 -I orchestra/bin/verify_manifests.py check`; every change to
   orchestra/contracts/ and every re-freeze since gate-P0 traced to an approved decision (D-025, D-042..D-046; the
   human pre-approved the D-046 module-name item; D-044/D-045/D-046 item 2 are conductor decisions implementing D-042 —
   judge whether they needed the human). No tolerance number or gate changed outside approved decisions.
4. check.py evidence hygiene after P1-T0 (I4-1..I4-4, I3-1 mitigation; infra f4330f1a put conftest/pyproject in scope):
   can `check.py gates P1` accept stale, partial, or other-data evidence? Does a missing implementation make a gate
   FAIL, not SKIP-PASS (importorskip + expected ids)?
5. Fixture provenance and independence: ~/data/golden/p1 built by unmodified KELP / Fix_W as written; R-001 common mode
   (kelp_reader fixtures and the fork read the same derived mesh); the fixw fixture independent of the adapter.
6. float64 leaks / dtypes, error handling (ValueError/refusals per L3, D-044), behaviour that would only fail on real
   forcing, over long horizons, or on the GPU (notes for Phases 2-5, incl. v1.17 math mode for w_from_continuity).
7. Report gates: G1.3 and G1.5 outputs in ~/data/derived/p1/reports/ contain every item of tolerances.yaml P1.G1.3 and
   P1.G1.5 report_contents (completeness only; the conductor judges the content).
8. Process deviations, judged not fixed: D-026 (architect split after maxTurns), P1-T1c login failure and rerun, fixtures
   approved by the conductor (D-043), contract amendments after approval (D-044..D-046), parallel BUILD tasks with a
   cross-dependency (P1-T5 needed P1-T4's decode_land), stale worktrees left (removal is the human's).
Rules: write only orchestra/reports/P1-AUDIT.md (Write the whole file each time). Read-only Bash otherwise; running
`orchestra/bin/run python tests/check.py suite ...` is allowed (it writes results only). Do not commit.
Final message: the verdict and the issue list with severities.
