"""Package parcels.gpu.cuda: CUDA implementation of the KELP step (contract v1.47 DM1).

This file holds only the NumPy 2.5 compatibility shim (MERGE_SPEC v1.47 DM7, D-110). Python runs a package's
``__init__.py`` before any of its submodules, so the shim is applied before numba.cuda is imported anywhere in the
package. It imports numpy only: no numba, no submodule, no CUDA call (v1.53 CX1, CX2).
"""

import numpy

# numba-cuda 0.30.4 (numba_cuda/numba/cuda/np/arrayobj.py:6860) calls np.row_stack, which NumPy 2.5 removed.
# To be removed when numba-cuda supports NumPy 2.5 (D-110). Idempotent: does nothing when numpy has row_stack.
if not hasattr(numpy, "row_stack"):
    numpy.row_stack = numpy.vstack
