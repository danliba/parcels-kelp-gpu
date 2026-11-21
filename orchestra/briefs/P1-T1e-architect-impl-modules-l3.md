# P1-T1e Contract v1 amendment: implementation modules, L3 north edge, two clarifications — architect (opus, high)
Main checkout; contract v1 (D-042, D-045) uncommitted in the working tree by design; tests frozen (P1-T3). [D-046]
Context: orchestra/reports/P1-T3-test-engineer.md "Contract issues". The human pre-approved item 1 as a small amendment.
1. Implementation module names (human, 2026-11-21: "record the chosen module names in MERGE_SPEC"). The frozen tests call
   the functions ON parcels.kelp.interfaces and parcels.gpu.interfaces (pytest.importorskip("parcels.kelp.interfaces"),
   ki.face_fluxes(...)); engineers may not edit interfaces.py (verify_manifests branch). So: name one implementation
   module per side (e.g. src/parcels/kelp/_conversion.py, owner integration-engineer; src/parcels/gpu/_wfield.py, owner
   numerics-engineer) and add a binding at the END of each interfaces.py that, when the implementation module exists,
   rebinds every contract name (functions and the dataclasses/enums the implementation provides) to the implementation;
   while it does not exist, the stubs stay (tests keep failing with NotImplementedError). Do not mask real import
   errors of an existing implementation module (e.g. importlib.util.find_spec first, then an unguarded import), and do
   not let the implementation add or remove contract names silently (e.g. bind an explicit list = the stub names; a
   missing name in the implementation is an ImportError). Who adds __init__.py (engineers, in BUILD; namespace
   packages work until then). MERGE_SPEC v1.8: table gains the implementation module per file and the binding rule.
2. L3 vs H6 (north edge, D-046): the W10 V files hold raw NaN at 42 faces V[k, ny-1, i] (33 columns, records 0 and 10)
   where H6 gives k < face level (the open north faces of the last row take the cell's own level, while GLORYS masks by
   the outer neighbour outside the crop). KELP decodes them to 0.0 (_layout.py:211) and G1.1 face_fluxes (approved,
   exact vs the fixture) requires that. Amend v1.7 L1/L3: at open-edge faces whose outer neighbour lies outside the crop
   (state exactly which: V[:, ny-1, :]; check whether any other edge face class can carry the same case under H6 and
   say so), a raw land marker (NaN) at k < face level decodes to 0.0 as KELP and is counted (not raised); the count goes
   to the results "extra"; every other L3 case unchanged. No tolerance number changes.
3. w_from_continuity (src/parcels/gpu/interfaces.py docstring and MERGE_SPEC v1.5 W2): state unambiguously
   w[:-1] = (reverse cumsum over k of div) / area, i.e. sum first, then one division (bit-exact with the fixture, P1-T3).
4. Land and below-floor values of e3b, e3u, e3v (and e3t, volume if affected): the fixture holds KELP's values at land
   columns and at k >= face level (e.g. e3b = 249.65 at land (0,0)); tests gate every point. State KELP's rule exactly
   in v1.6 (from E/kelp/readers/nemo/_mesh.py:225-238 and _vertical.py:74-115: what nemo_cgrid_thickness and the e3b
   construction give where nlev = 0 or k >= kb), so the engineer reproduces it from the contract, not from guessing.
5. L3 planted markers at wet T/W points: no Phase 1 interface can check them (decode_land takes no mesh). State in v1.7
   L3 that the T/W wet-point refusal is exercised from Phase 2 (where the mesh is in scope) — no Phase 1 test.
Change-log line "P1-T1e, reason D-046" in every edited file. Do not edit orchestra/DECISIONS.md (conductor writes D-046).
Do not change any tolerance number, gate, suite, prefix or test path; if you believe one must change, stop and report OPEN.
Files to read: orchestra/reports/P1-T3-test-engineer.md; orchestra/contracts/MERGE_SPEC.md v1.1 (H6), v1.5 (W2), v1.6,
v1.7, v1.8; src/parcels/kelp/interfaces.py, src/parcels/gpu/interfaces.py; tests/contract/p1lib.py lines 1-40 and
225-245 (how tests import); E/kelp/readers/nemo/_mesh.py:200-258; _vertical.py:74-151; _layout.py:168-232;
reader.py:187-210 (E = path in orchestra/briefs/_common.md).
Files you may write: orchestra/contracts/MERGE_SPEC.md (tolerances.yaml only if a reason text must point to item 2);
src/parcels/kelp/interfaces.py, src/parcels/gpu/interfaces.py.
Tests that must pass: none (no Bash). The conductor checks afterwards that both interfaces modules import, that every
stub name is still present, and that the frozen suites still fail 81/81 and 29/29 on the stubs.
Attempt budget: one session. Dependencies: P1-T3 done.
Report path: final message -> orchestra/reports/P1-T1e-architect.md: per item what changed; the module names and the
binding code; inputs for the BUILD briefs (P1-T4 integration, P1-T5 numerics).
