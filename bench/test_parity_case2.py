import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parity_case2 as P  # noqa: E402


def _dump(path, ids, lon, lat, z, st=None, fr=None):
    n = len(ids)
    np.savez(path, particle_id=np.asarray(ids, np.int64), lon=np.asarray(lon, np.float64), lat=np.asarray(lat, np.float64),
             z=np.asarray(z, np.float64), kelp_status=np.ones(n, np.int8) if st is None else np.asarray(st, np.int8),
             failure_reason=np.zeros(n, np.int8) if fr is None else np.asarray(fr, np.int8))


def test_identical(tmp_path):
    _dump(tmp_path / "a.npz", [1, 2, 3], [-80, -80.1, -80.2], [-10, -10.1, -10.2], [1, 2, 3])
    _dump(tmp_path / "b.npz", [1, 2, 3], [-80, -80.1, -80.2], [-10, -10.1, -10.2], [1, 2, 3])
    r = P.compare_day(tmp_path / "a.npz", tmp_path / "b.npz")
    assert r["bit_identical"] == 3 and r["h"]["max"] == 0 and r["v"]["max"] == 0 and r["code_disagree"] == 0


def test_moved_code_and_unmatched(tmp_path):
    _dump(tmp_path / "a.npz", [1, 2, 3, 9], [-80, -80, -80, 0], [0, 0, 0, 0], [1, 2, 3, 0], st=[1, 1, 3, 1])
    # particle 2 moved 0.001 deg lat = 111.12 m and 0.5 m deep; id 3 code differs; id 9 only on GPU, id 7 only on CPU
    _dump(tmp_path / "b.npz", [1, 2, 3, 7], [-80, -80, -80, 0], [0, 0.001, 0, 0], [1, 2.5, 3, 0])
    r = P.compare_day(tmp_path / "a.npz", tmp_path / "b.npz")
    assert r["matched"] == 3 and r["unmatched_gpu"] == 1 and r["unmatched_cpu"] == 1
    assert r["alive_both"] == 2 and r["bit_identical"] == 1
    assert abs(r["h"]["max"] - 111.12) < 1e-6 and abs(r["v"]["max"] - 0.5) < 1e-12
    assert r["code_disagree"] == 1 and r["code_disagree_ids_first20"] == [3]
    assert r["code_agree"] == 2


def test_thresholds_read():
    t = P.read_thresholds()
    assert t["horizontal_m"]["p95"] == 1.0 and t["vertical_m"]["max"] == 1.0
