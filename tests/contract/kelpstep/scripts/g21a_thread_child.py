"""Child process of test_g21a_math_mode.py thread_count (MERGE_SPEC v1.45 TC2): one P2.G2.1 per_step step from F-P start_h000
(elem hints -1), with the step mesh built in this process; writes the arrays after the step and the thread facts to argv[1] (npz).

Run only by the test, with NUMBA_NUM_THREADS set (1) or removed (default) in the environment before Python starts.
"""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # tests/contract (p2lib)
import numba  # noqa: E402

import p2lib  # noqa: E402
import parcels.gpu.step.interfaces as si  # noqa: E402

t0 = time.perf_counter()
s = p2lib.start_state(0)
mesh = p2lib.step_mesh()
vel = p2lib.record_velocity_fixw(int(s["idx_vel"]))
nxt = int(s["idx_vel_next"])
vel_next = None if nxt < 0 else p2lib.record_velocity_fixw(nxt)
lon, lat, z, st, fr, el = p2lib.step_args(s["lon"], s["lat"], s["z"], s["status"], s["failure_reason"], None)
alive_before = int((st == 1).sum())
u, v, w = si.kelp_rk4_step(lon, lat, z, st, fr, el, mesh, vel, vel_next, float(s["dt_to_next"]), 1200.0, 1.0)
np.savez(sys.argv[1], lon=lon, lat=lat, z=z, kelp_status=st, failure_reason=fr, elem=el, u=u, v=v, w=w,
         config_threads=numba.config.NUMBA_NUM_THREADS, get_num_threads=numba.get_num_threads(),
         threading_layer=str(numba.threading_layer()), alive_before=alive_before, alive_after=int((st == 1).sum()),
         wall_s=time.perf_counter() - t0)
