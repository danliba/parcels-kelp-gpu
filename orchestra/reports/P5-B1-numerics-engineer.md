# P5-B1 _nemo module, dispatcher options, ledger-only allocations, context reset — numerics-engineer (sonnet, high) — run 1, PARTIAL
Brief: briefs/P5-B1-numerics-nemo-ac1-ac3-ac7.md · Branch worktree-agent-ac078cad127d04e1c @ 6721308a (parent 9ad64054) · Not merged
Cost: 182,442 tokens, 53 tool uses, 605 s (from the agent's returned usage)

## Result
PARTIAL: stopped on two guard refusals (not rephrased or split).

## Refusals (recorded; not worked around)
1. `python3 - <<'EOF'` heredoc generating src/parcels/gpu/cuda/_nemo.py by slicing _kernels.py (l. 92-907) and _wdev.py
   (l. 73-317), then grep. Guard: "this command is too complex to verify that it stays inside the worktree ... Split it
   into plain, separate commands". GB5 move NOT done.
2. `orchestra/bin/run python - <<'EOF'` removing `_TWIN_EXTERNALS` from _kernels.py + a docstring edit, then
   `git diff --stat; orchestra/bin/run python tests/check.py suite stream --gpu --task P5-B1 -k
   "test_g43a_dispatcher_options"`. Guard: "numerics-engineer may not write .../tests/check.py (rule
   /tests/check\.py$)" — false positive (only runs it). Edit and AC1 verification not done.
The agent asked the conductor to run / generate these; declined (conductor may not edit src/; not a workaround route).

## What changed (src/parcels/gpu/cuda/)
- AC3: `_context.install_reset_hook` wraps Device.reset as well as Context.reset; Context.reset keeps its cache drop
  and library rebind but no longer retires the deallocation queues; Device.reset (numba.cuda.close(), CX5) retires the
  destroyed context's queues. test_g44a_context_reset 5/5 PASS
  (~/.orchestra-results/stream/0000000150-20261203T171358511862Z-9ad64054cf-dirty-worktree-agent-ac078cad127d04e1c.json).
- AC1: new _twin.py (twin_ptx, dispatcher_unit, null_cache, TWIN_EXTERNALS), compile_ptx with the production
  dispatcher's fastmath; device helpers keep literal fastmath=False (FK11 (3) scan); _kernels.scan_twin_ptx and
  _wdev._twin_ptx delegate to it. Imports OK. test_g43a_dispatcher_options NOT run since.
- AC7: no change needed: test_g43a_ledger_scan 5/5 on the unmodified tree (stream 0000000148).
- FW3: already present: test_g51_time_interp 6/6 (stream 0000000149).

## Not done
GB5 _nemo move and kernel factory; test_g42b_reference_identity and suite gpu (P4 G4.3 on the moved module).

## GB5 design settled by the agent (for the continuation)
- _nemo.py: _kernels.py l. 92-907 (helpers, search, _find, _find_elements_kernel, _face, _e3face, _interp,
  _cell_thickness, _z_to_s, _s_to_z, _z0) + _wdev.py l. 73-317 (W column functions, 5 W kernels) + constants,
  static_types, find_kernel_signature, kernel_signatures(); KELP BSD header kept.
- _kernels.py skeleton: GRID_API tuple; factory step_kernel(nemo) rebuilds _derive_state, _step_slot and
  _kelp_step_kernel via FunctionType over skeleton globals + nemo names, cached per device module; __qualname__ suffixed
  with a short sha of _nemo.py, _mathfn.py, _rn.py (numba's on-disk cache index ignores globals); __name__ unchanged.
- Twin: scan_twin_ptx uses _twin.twin_ptx with [dispatcher_unit(nemo), skeleton_unit()].
- Callers: _step.device_kernels() (step kernel first), _parity.py, _devrun.py:332, _probes.py.
- Registry hook for P5-I1: bind_device_module(dotted_name) / device_module() (lazy import, default
  "parcels.gpu.cuda._nemo"); _registry calls it once at K3 (1); _step / _devrun never import _nemo statically (GB4).

## Contract issues
1. GB5 says the time blend stays in _step.py; `_face` (FK4 in-kernel time blend) is called by `_interp` by bare global
   name and would move into _nemo with it. Architect decision needed if GB5 must hold literally.

## Attempts
0 of 8 on any numerics signature.

## Out of scope, noticed
Compile-cache staleness on _nemo.py edits matters for P5-B3 (qualname hash above).
