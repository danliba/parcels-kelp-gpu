"""Run in the oracle env (orchestra/bin/run-oracle python bench/stock_gridedge_check.py): applies case2.make_record_grid_edge's kernel to a
real stock ParticleSet view, one particle forced to state 52, and prints the recorded list as JSON on the last line."""
import json
import sys
from pathlib import Path

import numpy as np
import parcels
from parcels._datasets.structured.generic import datasets_sgrid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import case2  # noqa: E402

ds = datasets_sgrid["ds_2d_padded_none"].rename({"U_C_grid": "U", "V_C_grid": "V"})
fs = parcels.FieldSet.from_sgrid_conventions(ds)
pset = parcels.ParticleSet(fieldset=fs, pclass=parcels.Particle, x=np.array([0.5, 1.25, 2.0]), y=np.array([0.5, 1.5, 2.0]),
                           z=np.array([0.0, 3.0, 0.0]), t=np.array([0, 0, 0], dtype="timedelta64[s]"))
pset._data["t"][1] = 7.0
pset._data["state"][1] = case2.STOCK_GRID_SEARCH_CODE
edge = []
case2.make_record_grid_edge(edge)(pset[np.arange(3)], fs)
print(json.dumps(edge))
