"""G0.2 golden_exists: ~/data/golden/p0/{parcels,kelp,analytic}/ each hold at least one output file and a
PROVENANCE.json (inputs with sha256, code versions, run config, time window W10 for parcels/kelp). Layout approved
2026-11-20 (D-009). Tests only READ golden data; they never regenerate it."""
import json

import pytest

from p0lib import GOLDEN, hex64_in


def keys_of(obj, acc=None):
    acc = set() if acc is None else acc
    if isinstance(obj, dict):
        for k, v in obj.items():
            acc.add(str(k).lower())
            keys_of(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            keys_of(v, acc)
    return acc


def has_key(obj, *fragments):
    return any(any(f in k for f in fragments) for k in keys_of(obj))


@pytest.mark.parametrize("kind", ["parcels", "kelp", "analytic"])
def test_golden_set_has_outputs_and_provenance(kind):
    d = GOLDEN / kind
    if not d.exists():
        pytest.skip(f"golden set not produced yet: {d} (oracle-keeper P0-T2 / P0-T6)")
    outputs = [p for p in d.rglob("*") if p.is_file() and p.name != "PROVENANCE.json"]
    assert outputs, f"{d} holds no output file"
    prov = d / "PROVENANCE.json"
    assert prov.is_file(), f"{prov} missing"
    obj = json.loads(prov.read_text())
    assert isinstance(obj, dict) and obj
    assert hex64_in(obj), f"{prov} records no sha256 of the inputs"
    assert has_key(obj, "input"), "PROVENANCE.json has no inputs entry"
    assert has_key(obj, "version", "commit", "env"), "PROVENANCE.json has no code versions"
    if kind in ("parcels", "kelp"):
        text = json.dumps(obj)
        assert has_key(obj, "config", "run", "param"), "PROVENANCE.json has no run configuration"
        assert has_key(obj, "window", "w10") or "W10" in text, "PROVENANCE.json has no time window"
        assert "W10" in text or "2013-10-11" in text, "the run window must be W10 (2013-10-01..2013-10-11)"
