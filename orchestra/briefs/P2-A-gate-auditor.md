# P2-A Phase 2 audit (two sessions: P2-AUD1 items 1-4, P2-AUD2 items 5-9) — gate-auditor (opus, high, maxTurns 120)
Goal: independent audit of Phase 2 (ORCHESTRA.md section 8 "Audit report") at the Phase 2 head, written to
/home/danliba/parcels-gpu/orchestra/reports/P2-AUDIT.md. Verdict (session 2 only) PASS / PASS-WITH-ISSUES (each issue
blocker / major / minor, with evidence file:line or results id) / FAIL. P2a (G1.1a, G1.4a) is audited with Phase 2.
TURN DISCIPLINE: session 1 writes P2-AUDIT.md in its first 3 turns with the full checklist skeleton ("in progress" per
item); every session Writes the whole file again after each item. Session 2 reads the file first and keeps items 1-4
as written (it may add a cross-reference, not rewrite). Prefer one read-only script that checks several things. Keep
the last 4 turns for the item summary (session 1) or the verdict (session 2).
Inputs (only these; no conversation): phase diff `git diff gate-P1..HEAD` (code: src/parcels/gpu/step/{_cpu,_search,
_cgrid}.py, src/parcels/kelp/run/_run.py, src/parcels/_core/{kernel,particleset}.py, src/parcels/kernels/__init__.py,
src/parcels/kelp/_conversion.py, src/parcels/gpu/_wfield.py; stubs src/parcels/{kelp,gpu}/interfaces.py,
src/parcels/gpu/step/interfaces.py, src/parcels/kelp/run/interfaces.py; oracle/p2_common.py, oracle/fixture_kelp_{step,
bracket,edge}.py; tests tests/contract/{kelpstep/,p2lib.py,conversion/test_g11a_*,wfield/test_g14a_*,expected_ids/});
contract orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; orchestra/DECISIONS.md D-048..D-064, OPEN-30,
OPEN-31; task reports orchestra/reports/P2-*.md; results ~/.orchestra-results/{harness,data,mesh,conversion,wfield,
kelpstep}/ and attempts.jsonl (the P2-V files are the gate evidence); manifests (tests/MANIFEST.sha256,
tests/golden/MANIFEST.sha256, orchestra/bin/INFRA.sha256); fixtures ~/data/golden/p2/*/PROVENANCE.json. KELP source
for comparison: the oracle env's kelp package (path in orchestra/briefs/_common.md, "E/").
Checklist:
Session 1 (P2-AUD1):
1. Step numerics vs contract and KELP: parcels.gpu.step against MERGE_SPEC v1.3, v1.12, v1.17 (M1-M5), v1.24 K4, K5,
   K10 (fastmath off everywhere on the path, no FMA contraction, KELP operation order, cos implementation per call site,
   P2-B1's transcendental list), v1.31 TR1 (separate helpers); the "verbatim port" claim for _search.py / _cgrid.py
   (spot-check against KELP); no `import kelp`; BSD-3 notices.
2. Run path vs contract: parcels.kelp.run and the front-end hooks against v1.5 W8 (production default continuity +
   fixw; tests continuity + residual), v1.13 ST1-ST8, v1.16 T1-T6, v1.24 K1-K8, v1.25 C1-C6 (D-053 mesh source order,
   "" -> error), v1.26 F1-F5 / R6, v1.29, v1.30 U1-U6, v1.31 TR2-TR3 (no fixed field list; cache keyed by record), and
   the D-064 clarifications (RETIRED hold, ACTIVE slots to user kernels). Stock path unchanged (P2-B2 ran 251 Parcels
   unit tests: check the diff of kernel.py / particleset.py for side effects on the stock path).
3. P2a: _conversion.py packed refusal (v1.7 L5) and read_tsw (L3/L5, R6); _wfield.py W9 refusal (OPEN-21 (a)).
4. Tests can fail and exercise their claims: stub-failure records (P2-T3, P2-T3b reports and results files), mutants
   (P2-T3, P2-T3b mutant 3); do the tests check what tolerances.yaml P2 / P2a say (G2.1 per_step bit-identical count
   reported, trajectory metrics at day 1 and 10, codes at all 60 times, G2.2 rows S1-S10 incl. the single knife-edge S3,
   G2.3 one-token diff and runs with config unset)? Any test that would pass with a plausible wrong implementation? The
   three test fixes during BUILD (D-062, D-063): did any relax an assertion?
Session 2 (P2-AUD2):
5. Manifests and edit history: `python3 -I orchestra/bin/verify_manifests.py check`; every change to
   orchestra/contracts/ and every re-freeze since gate-P1 traced to an approved decision (D-049..D-064; D-054 standing
   rule: were the conductor-approved clarifications D-055, D-058..D-061, D-064 really pure, or did any change a number,
   tolerance, gate or expected outcome?). No tolerance number or gate changed outside approved decisions.
6. Gate evidence: can `check.py gates P2` / `gates P2a` pass on stale, partial, dirty or other-data evidence? Are the
   P2-V results at a clean commit with no overrides and all expected ids?
7. Fixture provenance and independence: p2 fixtures built by unmodified KELP (oracle env), self-checks as claimed
   (P2-T2d report written by the conductor from artefacts: check it against PROVENANCE.json), common-mode risk
   (R-001; fork step ported from KELP: what independent evidence remains, e.g. analytic cases?).
8. float64 / dtypes, error handling (refusals), behaviour that would only fail on real forcing, long horizons or the
   GPU: R-009 knife-edge S3, OPEN-30 (dt_to_next < dt), OPEN-31 (NaN starts), the per-mesh cache, performance notes
   (compile ~12.5 s, 0.16 s per 10k step) — notes for Phases 3-5.
9. Process deviations, judged not fixed: P2-T2d final message lost (report by conductor), sessions lost to usage limit,
   test fixes during BUILD (D-062, D-063), P2-B3 not spawned (B2 covered its targets), Co-Authored-By trailer in
   8596d2b7 contrary to CLAUDE.md, untracked oracle/_search_copy.tmp.
Rules: write only orchestra/reports/P2-AUDIT.md (Write the whole file each time). Read-only Bash otherwise; running
`orchestra/bin/run python tests/check.py suite ...` is allowed (it writes results only). Do not commit.
Final message: session 1 — item summaries and issues so far; session 2 — the verdict and the full issue list with severities.
