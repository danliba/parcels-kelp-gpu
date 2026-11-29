"""G4.1 reference_content (tolerances.yaml P4.G4.1 reference_content; MERGE_SPEC v1.58 CR1, CR7, v1.65 F-C). Judged before any other
G4.1 comparison; needs no GPU code (a fixture check and a static scan of this suite), so these tests run, and pass, on the stubs.

CR1: F-C's PROVENANCE names the commit of tag gate-P3 (R-010: the reference is the fork's CPU build that passed G2.1 and G3), its
self-check "per_step gate-P2 == gate-P3 bitwise" passed (and every other self-check (2)-(4) too), and every F-C file verifies
against the golden manifest (and against the sha256 the PROVENANCE lists).
CR7: no GPU test runs the CPU build's step or execute to make a reference: a static (ast) scan of every .py file of this suite finds
no call of parcels.gpu.step.interfaces.kelp_rk4_step and no PARCELS_KELP_DEVICE value other than "cuda" outside
test_g41_resume.py (its reported GPU -> CPU case). The scan is tested on planted sources (each form is reported).
"""
import ast
import hashlib
import subprocess
from pathlib import Path

import p2lib
import _gpulib as G

HERE = Path(__file__).resolve().parent


def _prov():
    p2lib.need(G.cref_path("PROVENANCE.json"), what="F-C PROVENANCE.json")
    return G.cref_json("PROVENANCE.json")


def _tag_commit(tag):
    p = subprocess.run(["git", "rev-parse", f"{tag}^{{commit}}"], cwd=str(G.REPO), capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


# ------------------------------------------------------------------------------------------------- CR1
def test_cr1_provenance_names_the_commit_of_tag_gate_p3():
    prov = _prov()
    want = _tag_commit("gate-P3")
    assert want, "tag gate-P3 does not resolve in this repository"
    g3 = prov["code"]["gate_P3"]
    assert g3["head"] == want, f"F-C was produced at {g3['head']}, tag gate-P3 is {want}"
    assert g3["tag"] == "gate-P3" and "gate-P3" in g3["tags"]
    wt = g3["worktree"]
    assert str(g3["parcels_file"]).startswith(wt), "parcels was not imported from the gate-P3 worktree"


def test_cr1_self_check_per_step_gate_p2_equals_gate_p3_bitwise():
    prov = _prov()
    chk = prov["self_checks"]["compare12"]["per_step_gateP2_equals_gateP3_bitwise"]
    assert chk["ok"] is True and chk["differing"] == [] and chk["max_abs_diff"] == 0.0, chk
    assert chk["n_arrays_compared"] > 0
    g2 = prov["code"]["gate_P2_part1_only"]
    assert g2["head"] == _tag_commit("gate-P2"), "the second per_step production was not at tag gate-P2"


def _ok_flags(node, path=""):
    """Every nested dict key "ok" with its path."""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "ok":
                out.append((path or "<root>", v))
            else:
                out += _ok_flags(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += _ok_flags(v, f"{path}[{i}]")
    return out


def test_cr1_every_self_check_of_the_producer_passed():
    prov = _prov()
    assert prov["self_checks_all_ok"] is True
    flags = _ok_flags(prov["self_checks"])
    assert len(flags) >= 20, f"only {len(flags)} self-check results found"
    bad = [p for p, v in flags if v is not True]
    assert not bad, f"self-checks not ok: {bad}"
    for part in ("part1_gate-P3", "part2", "part3", "part5", "part6", "part7", "part8", "det"):
        assert part in prov["self_checks"], f"self-check group {part} missing"


def _manifest():
    p2lib.need(p2lib.MAIN_MANIFEST, what="golden manifest")
    out = {}
    for ln in p2lib.MAIN_MANIFEST.read_text().splitlines():
        if ln.strip():
            h, rel = ln.split(None, 1)
            out[rel.strip()] = h
    return out


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def test_cr1_every_fc_file_verifies_against_the_golden_manifest_and_the_provenance(record_property):
    prov = _prov()
    man = _manifest()
    listed = prov["files"]
    on_disk = sorted(str(p.relative_to(G.CPU_REF)) for p in G.CPU_REF.rglob("*") if p.is_file())
    record_property("n_files", len(on_disk))
    assert sorted(set(on_disk) - {"PROVENANCE.json"}) == sorted(listed), "files on disk differ from the PROVENANCE file list"
    bad = []
    for rel in on_disk:
        actual = _sha(G.CPU_REF / rel)
        key = f"p4/cpu_ref/{rel}"
        if man.get(key) != actual:
            bad.append(f"{key}: manifest {man.get(key)} != file {actual}")
        if rel in listed and listed[rel]["sha256"] != actual:
            bad.append(f"{rel}: PROVENANCE {listed[rel]['sha256']} != file {actual}")
    assert not bad, bad[:5]


# ------------------------------------------------------------------------------------------------- CR7 scan
STEP_IFACE = "parcels.gpu.step.interfaces"
DEVICE_VAR = "PARCELS_KELP_DEVICE"


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return None if base is None else f"{base}.{node.attr}"
    return None


def _is_device_key(node):
    return (isinstance(node, ast.Constant) and node.value == DEVICE_VAR) or (isinstance(node, ast.Name) and node.id == "DEVICE_ENV")


def _value_problem(val):
    if isinstance(val, ast.Constant) and val.value == "cuda":
        return None
    return f"value {ast.unparse(val)!r}"


def scan_source(src: str, allow_other_devices: bool) -> list[str]:
    """CR7 over one source text: calls of the CPU kelp_rk4_step and (unless allowed) PARCELS_KELP_DEVICE values other than "cuda"."""
    tree = ast.parse(src)
    mods, names = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == STEP_IFACE:
                    mods.add(a.asname or a.name)
        elif isinstance(n, ast.ImportFrom):
            if n.module == STEP_IFACE:
                names |= {a.asname or a.name for a in n.names if a.name == "kelp_rk4_step"}
            elif n.module == "parcels.gpu.step":
                mods |= {a.asname or a.name for a in n.names if a.name == "interfaces"}
    problems = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id in names:
                problems.append(f"line {n.lineno}: call of the CPU kelp_rk4_step")
            elif isinstance(f, ast.Attribute) and f.attr == "kelp_rk4_step":
                base = _dotted(f.value)
                if base in mods or base == STEP_IFACE or (base or "").endswith("step.interfaces"):
                    problems.append(f"line {n.lineno}: call of the CPU kelp_rk4_step")
        if allow_other_devices:
            continue
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if k is not None and _is_device_key(k) and _value_problem(v):
                    problems.append(f"line {n.lineno}: {DEVICE_VAR} {_value_problem(v)}")
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Subscript) and _is_device_key(t.slice) and _value_problem(n.value):
                    problems.append(f"line {n.lineno}: {DEVICE_VAR} {_value_problem(n.value)}")
        elif isinstance(n, ast.Call):
            if len(n.args) >= 2 and _is_device_key(n.args[0]) and _value_problem(n.args[1]):
                problems.append(f"line {n.lineno}: {DEVICE_VAR} {_value_problem(n.args[1])}")
            for kw in n.keywords:
                if kw.arg == DEVICE_VAR and _value_problem(kw.value):
                    problems.append(f"line {n.lineno}: {DEVICE_VAR} {_value_problem(kw.value)}")
    return problems


def _suite_files():
    return sorted(HERE.glob("*.py")) + sorted((HERE / "scripts").glob("*.py"))


def test_cr7_no_cpu_reference_run_in_the_gpu_suite(record_property):
    files = _suite_files()
    record_property("n_files_scanned", len(files))
    assert len(files) >= 13, "the scan saw too few files of the suite"
    bad = {}
    for f in files:
        probs = scan_source(f.read_text(), allow_other_devices=f.name in ("test_g41_resume.py", "gpu_resume_child.py"))
        if probs:
            bad[f.name] = probs
    assert not bad, bad


def test_cr7_scan_reports_each_planted_form():
    plants = {
        "attribute call": "import parcels.gpu.step.interfaces as si\nsi.kelp_rk4_step(1)\n",
        "plain import call": "import parcels.gpu.step.interfaces\nparcels.gpu.step.interfaces.kelp_rk4_step(1)\n",
        "from-import call": "from parcels.gpu.step.interfaces import kelp_rk4_step as k\nk(1)\n",
        "package alias call": "from parcels.gpu.step import interfaces as si\nsi.kelp_rk4_step(1)\n",
        "environ item cpu": "import os\nos.environ['PARCELS_KELP_DEVICE'] = 'cpu'\n",
        "environ item unset": "import os\nos.environ['PARCELS_KELP_DEVICE'] = None\n",
        "dict value": "d = {'PARCELS_KELP_DEVICE': 'cpu'}\n",
        "setenv call": "monkeypatch.setenv('PARCELS_KELP_DEVICE', 'CUDA')\n",
        "keyword": "f(PARCELS_KELP_DEVICE='cpu')\n",
        "non literal": "x = 'c'\nd = {'PARCELS_KELP_DEVICE': x}\n",
    }
    for name, src in plants.items():
        assert scan_source(src, False), f"planted form not reported: {name}"
    assert not scan_source("import parcels.gpu.cuda.interfaces as ci\nci.kelp_rk4_step(1)\n"
                           "d = {'PARCELS_KELP_DEVICE': 'cuda'}\n", False), "the GPU kelp_rk4_step and the cuda value must pass"
    assert not scan_source("os.environ['PARCELS_KELP_DEVICE'] = 'cpu'\n", True), "the resume file's cases are allowed"
