# P1-T1e Contract v1 amendment: implementation modules, L3 north edge, clarifications — architect (opus, high)
Brief: briefs/P1-T1e-architect-impl-modules-l3.md · Main checkout · Commits: with the step-3 bundle
Cost: 187,344 tokens, 71 tool uses, 598 s (conductor, from agent usage)
## Result
PASS — items 1-5, no OPEN; no tolerance number, gate, suite, prefix or test path changed. Conductor checks: both
interfaces import; _implementation None (stubs bound); 11 / 12 contract names present; YAML parses; conversion 0/81 and
wfield 0/29 on the stubs (results 20261121T215515439977Z / 20261121T215520514077Z at 0c33f9e3b6-dirty); manifest
mismatches only MERGE_SPEC.md and tolerances.yaml (re-freeze P1-T3b).
## What changed
1. MERGE_SPEC v1.8: implementation modules parcels.kelp._conversion (integration-engineer) and parcels.gpu._wfield
   (numerics-engineer); binding rules 1-5 (explicit _CONTRACT_NAMES; find_spec None -> stubs stay; unguarded import;
   ImportError on missing name, re-exported stub, or mismatch of parameters/defaults (Numba via py_func), dataclass
   fields/defaults/frozen/public attrs, enum members/values/order; rebinding of listed names only). __init__.py by
   engineers, empty or importing only .interfaces. Binding blocks appended to both interfaces.py.
2. v1.7 L1/L3 (+ pointer in v1.1 H6): at V[k, ny-1, i] with k < face_levels_v[ny-1, i] raw NaN -> 0.0 as KELP, counted
   (extra `north_edge_nan_to_zero`, not gated), in face_velocities and face_velocities_from_sgrid; fill, |v| > 1e30,
   +-inf still refused there. Other edge classes checked: U[:, :, nx-1] level 0 (rule 4); frame faces and interior
   faces match GLORYS's mask; V[:, ny-1, nx-1] level 0. tolerances.yaml land_decoding reason points to L3 (text only).
3. v1.5 W2 + docstring: w[:K] = (reverse cumsum over k of div) / area, sequential sum then one division; signed zeros
   from mask multiplication compare equal.
4. v1.6 new row P6: e3b = e3t_0[mb-1] where mb >= 1 incl. the frame (nlev = 0 there), 0.0 where mb = 0; e3t = dzw[k]
   except e3t[nlev-1] = e3b; volume = area*e3t everywhere; e3u = dzw[k] except at kbu = first k with
   |e3u_0[k] - dzw[k]| > 1e-4*dzw[k] (-1 if none) where e3u_0[kbu], at every face; e3v likewise.
5. v1.7 L3: T/S/W wet-point refusal exercised from Phase 2; Phase 1 tests U/V and decode_land's value checks.
## Inputs for BUILD
P1-T4: write src/parcels/kelp/_conversion.py + __init__.py; all 11 names with exact stub signatures (KelpLayout frozen,
same fields/defaults, properties pad_cols, pad_row, shape, c0, ni; ConvertedMesh same fields); never import
parcels.kelp.interfaces or kelp; P6 values exactly; L3 with the north-edge exception, message names variable, record,
k, j, i; derived mesh only. P1-T5: src/parcels/gpu/_wfield.py + __init__.py; WSource/WSurface identical; KelpReaderFixture
frozen, same fields; W2 sum-then-divide; no T/W wet-point refusal in Phase 1; CPU NumPy only.
## Contract issues
none. Follow-up: conversion suite must record north_edge_nan_to_zero (P1-T3b).
## Out of scope, noticed
Not re-measured by the architect: 42 points / 33 columns, e3b = 249.65 at (0,0), static NaN pattern (P1-T3 figures).
