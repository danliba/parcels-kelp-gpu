# P1-T1d Contract v1 amendment: Fix_W's own z — architect (opus, high)
Brief: briefs/P1-T1d-architect-fixw-z.md · Main checkout · Commits: with the step-3 bundle
Cost: 115,621 tokens, 44 tool uses, 401 s (conductor, from agent usage)
## Result
PASS — contract follows Fix_W as written (z = -depthw_ps, D-045); no tolerance number, gate, suite, prefix, subset,
horizon, metric or test path changed; gates.yaml untouched. Conductor: YAML parses, stubs import, signatures below.
## What changed
- MERGE_SPEC: change log; v1.0 OPEN-4 resolution note; v1.3 V1 (false "reproduction uses depthw" sentence replaced);
  v1.5 header, W6 reproduction part (d = depthw_ps; exact cells 4-5 construction; depthw_ps[m] == H_bottom bitwise; floor
  0 by construction, reported not gated), floor paragraph replaced by the finding (P1-T1c formula withdrawn); v1.7 L4
  (golden NaN at k > mbathy_raw and land; wet-point comparisons); v1.8 (fixw_reproduce covers cells 7, 10, 12-14, 18;
  new stub fixw_depthw_ps); v1.9 (found z; depthw not an input; depthw_ps not stored; w_vd f4 = velocity_float32=True note).
- tolerances.yaml (text only): P1.G1.4 fixw_reproduction_day quantity/reason (depthw_ps, NaN outside compared set,
  0 differing points expected, unchanged 1-ulp bound explained); P1.G1.4 surface_and_floor_zero precondition
  depthw_ps[0] == 0 and reason; P4b.G1.4b quantity/reason.
- src/parcels/gpu/interfaces.py: new `fixw_depthw_ps(e3t_1d, e3t_ps, mbathy_raw) -> F64 (50, ny, nx)`;
  `fixw_reproduce(w_file_up, depthw_ps, h_bottom, mbathy_raw) -> F32` (was depthw (50,)); ValueError on shape mismatch,
  depthw_ps[0] != 0, non-finite depthw_ps/h_bottom at wet k <= mbathy_raw; fixw_h_bottom docstring (sequential sum).
## Inputs changed for the test-engineer
test_g14_fixw_day: depthw_ps = fixw_depthw_ps(...) and H = fixw_h_bottom(...) from the derived mesh, then
fixw_reproduce(w_dec, depthw_ps, H, mbathy_raw); golden depthw is not an input; compare only k < mbathy_raw at
mbathy_raw > 0; report floor values (0 non-zero expected) and the count of wet columns with depthw_ps[m] == H bitwise
(121,997 expected). test_g14_surface_floor (3): precondition depthw_ps[0] == 0 at every column. test_g14b: same per record.
## Contract issues
none (no OPEN)
## Out of scope, noticed
P0 text: tolerances P0.G0.5b column_depth_fixw reason ("may sum partial chunks") and MERGE_SPEC section 5 row 6 ("not
guaranteed") are now known to be sequential; no number depends on them (future text pass).
