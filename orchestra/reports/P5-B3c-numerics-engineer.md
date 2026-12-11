# P5-B3c PW10 vectorised release-desync warning — numerics-engineer (opus, high)
Brief: briefs/P5-B3c-numerics-engineer-pw10.md · Worktree branch: worktree-agent-a36ff2499ee3de818 · Commit: 35518f91 (base d297fba7)
Cost: 133,968 tokens, 57 tool uses, 5,218 s (from the agent's returned usage)
## Result
STOPPED (refused command) with the change committed: kelpstep (incl. G2.3c), output, harness, unit tests pass;
runloop fails only on frozen P5b G3.1b (expected); stream --gpu: 9 G4.2d expected failures + 91 CUDA_ERROR_CONTEXT_IS_DESTROYED
failures / errors (not diagnosed) -> conductor control run on main.
## What changed
src/parcels/_core/particleset.py `_warn_outputdt_release_desync` only (+34 / −2): falsy outputdt returns; fast path for
plain 1-D f/i/u ndarray with scalar starttime / outputdt under errstate(all="call") (finite-only remainder; float diff);
the old generator kept verbatim as the reference path for every other input, integer differences, exceptions or any
floating-point flag. warnings.warn call unchanged.
## Tests
Unit tests (tests/test_particleset*.py, test_particlefile.py): 149 / 149 before and after.
kelpstep 275/275 (0000000230); G2.3c speed ratio 0.0098 (old 0.8925 s, new 0.00878 s); 6.6 M rows 5.896 s -> 0.0928 s.
runloop 129/186 (0000000231): 57 = P5b G3.1b (unknown key), signature 9d6a222f1a4d (as on main).
output 85/85 (0000000233); harness 77/77 (0000000235).
stream --gpu 82/182 (0000000236, cc5a4bf9e35d): 9 G4.2d (unknown key) + 91 CudaAPIError CUDA_ERROR_CONTEXT_IS_DESTROYED
from test_g43a onward (first in-process CUDA test after g42d), incl. g51, g53, all G5.7 setup errors.
Scratch equivalence: /tmp/claude-1000/s/569036504336/scratchpad/equiv.py, 9,936 cases equal (warning presence, text,
filename / line, exceptions, RuntimeWarning texts); only difference: NumPy's own overflow RuntimeWarning line
(|t − starttime| > 1.8e308) at particleset.py:561 instead of 530.
## Attempts
runloop 9d6a222f1a4d 1/5 (expected); stream cc5a4bf9e35d 1/5.
## Refusal (recorded)
Read-only `orchestra/bin/run python -c "json.load(...)"` of a ~/.orchestra-results file refused by the guard (rule
/\.orchestra-results(/|$)); stopped per brief. Infra list item for the human (guard: read-only python -c on results).
## Contract issues
1. Generator kept verbatim as the reference path (non-ndarray / FP-flag inputs); "replace by one vectorised test" read
   as "the call site's input takes the vectorised path" -> architect to confirm.
2. Overflow-only cases: NumPy RuntimeWarning reported at a different line of the same file; not in G2.3c's table.
## Out of scope, noticed
Guard blocks read-only python -c reads of results JSON. BC13 pair and D-196 identity: P5-P2.
