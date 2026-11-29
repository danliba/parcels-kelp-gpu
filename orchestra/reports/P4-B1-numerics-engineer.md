# P4-B1 CPU RNG twin — numerics-engineer

Brief: orchestra/briefs/P4-B1-numerics-cpu-rng.md.
- Branch worktree-agent-acd819940035f6784, commit 9df90cd1.
- Merged 7359557f (--no-ff).
Cost: 38,104 tokens, 9 tool uses, 70 s.

## Result
PASS. src/parcels/gpu/rng/_cpu.py (122 lines, the only file):
- `rng_hash`, `rng_uniforms`, `rng_normals` wrap `@njit(cache=True)` kernels. Fastmath is off and there is no parallel.
- The kernels copy KELP 1.1.0 numerics/diffusion.py (e72e3b76) in operand order: the SplitMix64 chain, the uniforms
  `((h>>32)&mask)*2^-32 + 2^-33`, and Box-Muller.
- All constants, masks and shifts are np.uint64 (RG3). RG1 refusals raise ValueError with no cast.
- No numba.cuda, no parcels.gpu.cuda, no interfaces import.

test_g42_rng.py: 3 passed (fixture check, rr2_1 bitwise against F-R, rg1[cpu]). 7 failed, all NotImplementedError
from the parcels.gpu.cuda stubs (GPU twin, P4-B2).

The brief expected rr2_5 to pass on its CPU part. In the frozen test it calls the GPU twin only. The agent checked its
logic against the CPU twin in a scratch script: 2796 k2 = 2^63+1 tuples and the 2^64-1 key positions match F-R. That
is not a gate run.

## Conductor merge check
- `verify_manifests branch`: 1 file, 0 outside the engineering paths. `check`: OK.
- Re-ran test_g42_rng.py on the branch under the gpu lock: 3 passed, 7 NotImplementedError.
- The kelpstep scans (g21a / g21b) cover gpu/step, kelp/run and kelp/io only, so the new module does not touch them.
  The gpu source scan (G4.3) is stub-gated.
