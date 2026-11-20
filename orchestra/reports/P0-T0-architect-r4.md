# P0-T0 Contract v0 amendment r4 (D-016, deepest wet level) — architect (claude-opus-5-5, effort as set by the conductor)
Brief: conductor message (P0-T0 amendment under D-016, approved by the human 2026-11-20) · Worktree branch: main (no worktree) · Commits: none (no Bash; the conductor commits)

Cost (conductor, from agent usage): 54,130 tokens · 22 tool uses · 240 s · model opus (architect definition), effort high
Conductor check: diff vs scratchpad/contract_pre_d016: gates.yaml identical; MERGE_SPEC additions only; tolerances.yaml only quantity/reason text of G0.5b schema and hdept_hdepw_brackets, no value change -> within D-016. Dropped gdepw_1d[50] definition is vacuous (global max mbathy 49); mesh tests fail on mbathy > 49 (P0-T1b).

## Result
PASS. I made the D-016 edits to tolerances.yaml (G0.5b `schema` and `hdept_hdepw_brackets`) and to MERGE_SPEC.md (sections 4 and 5), and added a change-log entry to each file. Nothing else changed.

## What changed
Line numbers are for the files after the edit.

orchestra/contracts/tolerances.yaml
- Lines 15-20: new change-log entry (2026-11-20, P0-T0 architect r4, reason D-016). It lists the changes and what stayed the same.
- Lines 289-293 (`hdept_hdepw_brackets.quantity`, raw part):
  - The lower bracket `gdepw_1d[m-1] - s <= hdepw` now says "for all m". It is unchanged.
  - The upper bracket `hdepw <= gdepw_1d[m] + s` now applies for m < 49 only. It is unchanged there.
  - For m = 49 (deepest wet level; NEMO level jpk = 50 is always land), the upper bracket is replaced by the exact identity `e3t_ps == hdepw - gdepw_1d[48]`: float64, abs 0, rel 0, no slack s. Marked "amended 2026-11-20, D-016".
  - The old definition `gdepw_1d[50] := gdepw_1d[49] + e3t_1d[49] for m = 50` is gone. With the upper bracket limited to m < 49, the bracket reaches gdepw_1d[48] at most, so nothing uses it any more. The text says it was dropped.
  - The hdept brackets `gdepw_1d[m-1] - s <= hdept <= hdepw + s` now say "for all m". They are unchanged.
  - The adapter part is unchanged.
- Lines 308-315 (`hdept_hdepw_brackets.reason`): the approved text is kept, followed by a new "Amended 2026-11-20 (D-016)" passage:
  - why the m = 49 upper bracket fails: about 1200 Peru columns in P0-T1, because NEMO stretches the deepest wet cell k = 48 to the true bathymetry (e3t_ps up to 2.02 x e3t_1d[48]);
  - the conductor's measurement: the identity holds to 0 m at all 1897 columns with m = 49;
  - why the identity is not used at m < 49: there it holds only to 0.082 m;
  - why the lower and hdept brackets stay.
- Line 316 (`hdept_hdepw_brackets.status`): the comment now also says "m = 49 upper bracket amended 2026-11-20 (D-016, human)". The status value is unchanged.
- Lines 325-328 (`schema.quantity`):
  - The bound `e3t_ps <= e3t_1d[mbathy-1] * (1 + 1e-3)` now applies at derived wet columns with mbathy < 49 only. It is unchanged there.
  - At derived wet columns with mbathy = 49 it is replaced by the exact identity `e3t_ps == hdepw - gdepw_1d[48]` (float64, abs 0, rel 0). Marked "amended 2026-11-20, D-016".
- Lines 334-342 (`schema.reason`): was one line, now a folded block. It keeps "contract with KELP's reader" and "mirrors KELP's 1e-3 check", the latter now for mbathy < 49. It then adds:
  - the D-016 failure and the measured stretching;
  - the 0 m identity at all 1897 columns;
  - why the bound stays at mbathy < 49 (ratio <= 1.0, identity only to 0.082 m);
  - that KELP takes e3b = e3t_0[nlev-1] and accepted stretched cells in the test-engineer's synthetic run;
  - that this is not specific to the test data.
- Unchanged: all abs, rel, horizon, metric, exact_expected, tests and subsets values, and every other entry.

orchestra/contracts/MERGE_SPEC.md
- Lines 19-21: new change-log entry (2026-11-20, P0-T0 architect r4, reason D-016).
- Lines 153-160 (section 4): new paragraph "Deepest wet level (added 2026-11-20, reason D-016)". It says:
  - mbathy max is 49 in GLORYS (global), and level jpk = 50 (k = 49) is always land;
  - the deepest wet cell k = 48 is stretched to the bathymetry: e3t_ps == hdepw − gdepw_1d[48] exactly (0 m at all 1897 Peru columns), up to ~2 × e3t_1d[48] (max 2.02);
  - the derivation does not change: e3t_0[48] = e3t_ps, and the faces still take the min;
  - the mbathy < 49 behaviour: ratio <= 1.0, identity only to 0.082 m;
  - KELP takes e3b = e3t_0[nlev−1] and accepted such cells in the test-engineer's synthetic run;
  - G0.5b checks the identity exactly at mbathy = 49 and keeps the approved bounds below.
- Line 175 (section 5): new row 10, "Deepest wet level, mbathy = 49 (added 2026-11-20, D-016)". KELP column: no special case, accepted in the synthetic run. Fix_W column: no special case. Contract column:
  - no conflict in the derivation;
  - the deepest-level rule;
  - the two G0.5b bounds hold only for mbathy < 49 and are replaced by the identity (abs 0, rel 0) at mbathy = 49.
- The section 4 variable table and rows 1-9 of section 5 are unchanged.

Not changed: gates.yaml, DECISIONS.md, any other tolerance, gate, test list or text.

## Tests
None run (no Bash). The mesh tests (test_g05b_schema.py, test_g05b_invariants.py) still have to be updated and re-frozen by the test-engineer (D-016).

## Attempts
Not applicable (contract edit only, no suite runs).

## Contract issues
1. **mbathy = 50 is now covered by neither branch.** No upper bracket or e3t_ps bound applies at m = 50, because the old gdepw_1d[50] branch is gone. D-016 says m = 50 never occurs (global max 49), but no G0.5b check asserts mbathy_raw <= 49. If a column with m = 50 ever appeared, the tests as specified would skip it without failing. Proposal for the human or conductor: the schema test asserts max(mbathy_raw) <= 49, or treats m = 50 as a failure. Not added, because it would be a new check.
2. **No bracket kept at m = 49 is impossible, but the hdept brackets are unmeasured.**
   - Lower bracket: the identity gives hdepw = gdepw_1d[48] + e3t_ps > gdepw_1d[48] whenever e3t_ps > 0, so it holds. The schema asserts e3t_ps > 0 only at derived wet columns. The raw part includes R, but R lies in the last column near the coast, so an R column with m = 49 is unlikely.
   - hdept brackets: NEMO zps places hdept inside the stretched bottom cell, between gdepw_1d[48] and hdepw, so both are satisfiable. But the conductor's evidence does not cover hdept at m = 49.
   - None of these was changed. If the hdept bracket fails at m = 49, that is a new finding.
3. **"Mirrors KELP's 1e-3 check" (schema reason) is unverified.** MERGE_SPEC section 5 row 3 places KELP's 1e-3 rel check on levels above the bottom, not on e3b, and KELP accepted e3t_ps of about 2 × e3t_1d[48]. So KELP probably has no e3b upper bound of that kind. I kept the phrase for mbathy < 49 as instructed and did not read KELP's source to check it.
4. **My standing instructions conflict with the brief.** They say to add a DECISIONS.md entry for every change and to write the full ORCHESTRA.md section 6 contract. The brief limits this task to the D-016 edits and forbids editing DECISIONS.md. I followed the brief; D-016 records the change.

## Out of scope, noticed
- MERGE_SPEC section 1 C5 test idea says "tmask[m] = 0 (if m < 50)". It is still correct, but with mbathy max 49 the parenthesis never matters.
- The Fix_W reference implementation needs no change, since Fix_W has no deepest-level special case. Only the two mesh tests change.
