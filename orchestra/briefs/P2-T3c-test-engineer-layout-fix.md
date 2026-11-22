# P2-T3c Test fix during BUILD: non-regional layout construction in test_g21_step_mesh — test-engineer (sonnet, medium, maxTurns 40), main checkout
Context (P2-B1 report, orchestra/reports/P2-B1-numerics-engineer.md): tests/contract/kelpstep/test_g21_step_mesh.py
test_build_step_mesh_is_deterministic_and_refuses_other_layouts builds its bad input with
dataclasses.replace(mesh.layout, periodic=True). The merged Phase 1 KelpLayout (src/parcels/kelp/_conversion.py:71,
__post_init__) refuses periodic / folded layouts at construction (NotImplementedError, OPEN-1), a valid reading of the
stub (src/parcels/kelp/interfaces.py KelpLayout docstring), so the test errors before build_step_mesh is called.
Conductor decision (D-062): test defect, not a code or contract change. Fix the construction only; the asserted outcome
stays exactly "build_step_mesh(mesh with a periodic layout) raises ValueError".
Do: (1) build the periodic layout without running __post_init__ (e.g. object.__new__(type(layout)) plus
object.__setattr__ for every field copied from mesh.layout, with periodic=True), and the same for fold="T" as a second
case in the same test or a parametrized one (both must raise ValueError from build_step_mesh); keep the determinism part
unchanged; a one-line comment citing D-062. Touch nothing else. (2) run the kelpstep suite on main (stubs: the test must
still FAIL with NotImplementedError from the build_step_mesh stub, not with an error from the layout construction; say
which). (3) If the expected ids change (parametrization), run `/home/danliba/parcels-gpu/orchestra/bin/run python
tests/check.py freeze-ids kelpstep`; then `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze
tests` and `... check` -> manifests OK. Do not commit.
Files to read: tests/contract/kelpstep/test_g21_step_mesh.py, tests/contract/p2lib.py; src/parcels/kelp/_conversion.py:55-80;
src/parcels/kelp/interfaces.py KelpLayout; src/parcels/gpu/step/interfaces.py build_step_mesh.
Files you may write: tests/contract/kelpstep/test_g21_step_mesh.py; tests/contract/expected_ids/kelpstep.json and
tests/MANIFEST.sha256 via freeze only.
Tests that must pass: stub record as in (2); manifests OK. Attempt budget: 3. Dependencies: P2-T3b (committed 1c2137e4).
Out of scope: any other test; src/. Report: final message -> orchestra/reports/P2-T3c-test-engineer.md (diff summary,
stub result, expected-id count, manifests).
