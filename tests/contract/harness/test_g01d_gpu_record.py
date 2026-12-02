"""G0.1d gpu_record (P5a; MERGE_SPEC v1.77 AC10, P4-AUDIT I9-1; tolerances.yaml P5a.G0.1d). A results JSON of a run of
a gpu-true suite (`suite <x> --gpu`) holds non-empty gpu_name, driver_version and cuda_driver_version from an nvidia-smi
query; a gpu-false record holds none of the three keys. Without a working nvidia-smi the values are "unavailable". Fake
nvidia-smi scripts on the scratch PATH plant the answers; one case uses the host's real tool when it exists. check.py
creates no CUDA context (CX3). Scratch clone, scratch results and locks, no data, no GPU work."""
import json
import os
import shutil

import pytest

from p0lib import clone_env, run, write_probe

KEYS = ("gpu_name", "driver_version", "cuda_driver_version")
FAKE_OK = '''#!/bin/sh
case "$*" in
  *--query-gpu*) echo "Fake GPU 9000, 999.99" ;;
  *) cat <<'EOT'
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 999.99                 Driver Version: 999.99         CUDA Version: 99.9     |
|-----------------------------------------+------------------------+----------------------+
EOT
  ;;
esac
'''
FAKE_BROKEN = "#!/bin/sh\necho 'NVIDIA-SMI has failed' >&2\nexit 9\n"


def bed(make_clone, tmp_path, fake=None):
    clone = make_clone()
    write_probe(clone, "gpuprobe", "def test_ok():\n    pass\n")
    env = clone_env(tmp_path)
    if fake is not None:
        d = tmp_path / "fakebin"
        d.mkdir()
        (d / "nvidia-smi").write_text(fake)
        (d / "nvidia-smi").chmod(0o755)
        env["PATH"] = f"{d}{os.pathsep}{env['PATH']}"

    def check(*args):
        return run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", *args], clone, env=env)

    def records():
        return [json.loads(f.read_text()) for f in sorted((tmp_path / "results" / "gpuprobe").glob("*.json"))]
    return check, records


def test_gpu_true_record_holds_the_nvidia_smi_values_and_gpu_false_holds_none(make_clone, tmp_path):
    check, records = bed(make_clone, tmp_path, FAKE_OK)
    p = check("suite", "gpuprobe", "--gpu")
    assert p.returncode == 0, p.stdout + p.stderr
    p = check("suite", "gpuprobe")
    assert p.returncode == 0, p.stdout + p.stderr
    gpu_rec, cpu_rec = sorted(records(), key=lambda r: r["seq"])
    assert gpu_rec["gpu"] is True and cpu_rec["gpu"] is False
    assert gpu_rec.get("gpu_name") == "Fake GPU 9000", gpu_rec.get("gpu_name")
    assert gpu_rec.get("driver_version") == "999.99", gpu_rec.get("driver_version")
    assert gpu_rec.get("cuda_driver_version") == "99.9", gpu_rec.get("cuda_driver_version")
    for k in KEYS:
        assert k not in cpu_rec, (k, cpu_rec.get(k))


def test_without_a_working_nvidia_smi_the_values_are_unavailable(make_clone, tmp_path):
    check, records = bed(make_clone, tmp_path, FAKE_BROKEN)
    p = check("suite", "gpuprobe", "--gpu")
    assert p.returncode == 0, p.stdout + p.stderr           # a missing tool never fails the run
    (rec,) = records()
    for k in KEYS:
        assert rec.get(k) == "unavailable", (k, rec.get(k))


@pytest.mark.skipif(shutil.which("nvidia-smi") is None, reason="no nvidia-smi on this host")
def test_the_hosts_real_nvidia_smi_gives_non_empty_values(make_clone, tmp_path):
    check, records = bed(make_clone, tmp_path)
    p = check("suite", "gpuprobe", "--gpu")
    assert p.returncode == 0, p.stdout + p.stderr
    (rec,) = records()
    for k in KEYS:
        assert isinstance(rec.get(k), str) and rec[k].strip() and rec[k] != "unavailable", (k, rec.get(k))
