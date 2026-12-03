# P5-B1b GB5 _nemo move and kernel factory; AC1 verified — numerics-engineer (sonnet, high)
Brief: briefs/P5-B1b-numerics-gb5-finish.md · Branch worktree-agent-a0c597f1ad9160527 @ 3b4df88b (merges P5-B1's 6721308a as a37af7aa; commits cf74ad06, 910753c4, 3b4df88b) · Not merged (waits for P5-I1 merge + P5-P0, OPEN-102 (a))
Cost: run 1 14,344 tokens, 5 tool uses, 33 s (blocked by worktree isolation); run 2 221,714 tokens, 100 tool uses,
5,243 s (from the agents' returned usage)

## Result
DONE. Branch check: "10 files changed, 0 outside engineering paths". No refusals in run 2; all edits Write / Edit.

## What changed (src/parcels/gpu/cuda/)
- _nemo.py (new): grid device functions from _kernels.py (helpers, nearest-node search, _find, _find_elements_kernel,
  _face, _e3face, _interp, _cell_thickness, _z_to_s, _s_to_z, _z0) and the W column functions + 5 W kernels from
  _wdev.py; text and order unchanged, literal fastmath=False / lto=False / cache=True; constants, RK4 A/B,
  static_types, find_kernel_signature, kernel_signatures, scan_twin_ptx; KELP BSD header (e72e3b76…). `_face` moved
  with `_interp` (D-180 C (a)).
- _kernels.py (skeleton): status constants, BLOCK_SIZE / MAX_CHUNK, GRID_API, plain-Python sources of _derive_state,
  _step_slot, _kelp_step_kernel and the hook variant; step_kernel(nemo=None) rebuilds over skeleton + _nemo globals,
  cached per module, raises on a missing GRID_API name; __qualname__ suffix sha1[:10] of _nemo / _mathfn / _rn
  sources; bind_device_module / device_module (lazy default parcels.gpu.cuda._nemo); hooked_kernel,
  step_kernel_signature, skeleton_unit, scan_twin_ptx.
- _wdev.py host only (function-level `from . import _nemo`); callers _step, _parity, _devrun, _probes updated;
  _TWIN_EXTERNALS removed (only _twin.TWIN_EXTERNALS).

## Tests (task P5-B1)
- stream -k "g42b or g43a or g44a or g51_time_interp": 29/29 PASS
  (~/.orchestra-results/stream/0000000157-20261203T184135976408Z-910753c420-worktree-agent-a0c597f1ad9160527.json).
- gpu full at 3b4df88b: 262/263 (0000000159); fail test_g42_prefetch::test_rt4_exactly_one_reader_thread_runs_during_a_run
  (max 0 reader-thread samples; 5 ms sampler; code untouched by this branch). Rerun -k g42_prefetch 10/10
  (0000000161). Flake noted: 1 of 8 on that signature.
- kelpstep full: 218/242 (0000000160); the 24 failures are g21c backend tests needing P5-I1's _registry.py.

## P5-B2 hook
`parcels.gpu.cuda._kernels.bind_device_module(parcels.gpu.backend._registry.device_module_of(backend))`, once at
K3 (1) where the cuda side is activated.

## Attempts
1 of 8 (rt4 flake).

## Out of scope, noticed
- Old numba cache files stay behind after _nemo edits (fresh qualnames; harmless).
- _probes' math probe kernel is cached by _probes.py's own stamp (pre-existing).
- GRID_API also lists static_types, find_kernel_signature, kernel_signatures, scan_twin_ptx, _find_elements_kernel:
  a second backend must provide them.
