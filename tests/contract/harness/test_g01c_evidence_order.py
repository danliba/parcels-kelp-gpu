"""G0.1c (P4a): evidence is ordered by `seq`, not by the wall-clock name stamp (MERGE_SPEC v1.46 OPEN-58 (a), approved
D-104; v1.55 TM1 / TM4; tolerances.yaml P4a.G0.1c evidence_order). The WSL clock steps back (P3-AUDIT N9-2): three
check.py runs are made with time.time and datetime.now patched to step back (each run earlier than the one before and
backwards inside the run), so the name stamps order the runs in reverse; `gates` must still take the newest by seq. A
record without seq never wins over a seq'd one. seq is unique under concurrent writers. Durations stay non-negative
under the stepping clock (TM1). Scratch clone, scratch results directory and locks, no data."""
import json
import re
import subprocess

from p0lib import clone_env, run, write_probe

WRAPPER = '''
"""Runs tests/check.py with the wall clock stepping back (a planted WSL clock step)."""
import datetime
import os
import runpy
import sys
import time

_real_time = time.time
_start = _real_time() - float(os.environ["FAKE_BACK_S"])
_calls = [0]


def fake_time():
    _calls[0] += 1
    return _start - 0.5 * _calls[0]                 # every call is earlier than the one before


class FakeDatetime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(fake_time(), tz)


time.time = fake_time
datetime.datetime = FakeDatetime
sys.argv = ["tests/check.py"] + sys.argv[1:]
runpy.run_path("tests/check.py", run_name="__main__")
'''
GATES = ("PX:\n  GX.1:\n    kind: P\n    suite: ordprobe\n    gpu: false\n    tests:\n"
         "      - tests/contract/ordprobe/test_ordprobe.py\n")


def seq_of_name(name):
    m = re.match(r"^(\d+)-", name)
    return int(m.group(1)) if m else None


def files(tmp_path):
    return sorted((tmp_path / "results" / "ordprobe").glob("*.json"))


def evidence_file(tmp_path):
    gj = json.loads(next((tmp_path / "results").glob("gates-PX-*.json")).read_text())
    return gj["gates"][0]["evidence_file"]


def bed(make_clone, tmp_path):
    clone = make_clone()
    write_probe(clone, "ordprobe", "def test_ok():\n    pass\n")
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(GATES)
    (tmp_path / "wrapper.py").write_text(WRAPPER)
    run_py = clone / "orchestra" / "bin" / "run"

    def check(*args, back=None):
        env = clone_env(tmp_path)
        cmd = [run_py, "python", "tests/check.py", *args]
        if back is not None:
            env["FAKE_BACK_S"] = str(back)
            cmd = [run_py, "python", tmp_path / "wrapper.py", *args]
        return run(cmd, clone, env=env)
    check("freeze-ids", "ordprobe")
    return clone, check


def test_stepping_back_clock_never_reorders_evidence(make_clone, tmp_path):
    """Three runs with a clock that steps back: their time stamps (and so the old name order) are reversed, the seq
    values rise 1 < 2 < 3 and the elapsed times stay >= 0; `gates` takes the newest by seq (the third run). A planted
    record without seq and a name that sorts last is not taken."""
    clone, check = bed(make_clone, tmp_path)
    for i in range(3):
        p = check("suite", "ordprobe", back=1000 * (i + 1))
        assert p.returncode == 0, p.stdout + p.stderr
    recs = {f: json.loads(f.read_text()) for f in files(tmp_path)}
    assert len(recs) == 3
    by_run = sorted(recs.items(), key=lambda kv: kv[1].get("seq", 0))
    seqs = [r.get("seq") for _, r in by_run]
    assert all(isinstance(s, int) for s in seqs) and seqs[0] < seqs[1] < seqs[2], seqs
    stamps = [r["time_utc"] for _, r in by_run]
    assert stamps == sorted(stamps, reverse=True) and len(set(stamps)) == 3, f"the planted clock did not step back: {stamps}"
    assert [seq_of_name(f.name) for f, _ in by_run] == seqs               # zero-padded prefix in the file name
    for _, r in by_run:
        assert r["elapsed_s"] >= 0 and r["lock_wait_s"] >= 0, (r["elapsed_s"], r["lock_wait_s"])   # TM1
    newest = by_run[-1][0]
    g = check("gates", "PX")
    assert g.returncode == 0, g.stdout + g.stderr
    assert evidence_file(tmp_path) == str(newest), (evidence_file(tmp_path), [f.name for f in files(tmp_path)])
    assert len(files(tmp_path)) == 3                                      # no re-run: the record was usable
    # a record without seq (every record written before this change), dressed as the newest by name, never wins
    old = {k: v for k, v in recs[newest].items() if k != "seq"}
    (newest.parent / "99991231T235959999999Z-preseq.json").write_text(json.dumps(old))
    g = check("gates", "PX")
    assert g.returncode == 0, g.stdout + g.stderr
    assert evidence_file(tmp_path) == str(newest), evidence_file(tmp_path)
    # with the seq'd records gone the pre-seq record is all that is left, and is still usable on its own
    for f in files(tmp_path):
        if "preseq" not in f.name:
            f.unlink()
    g = check("gates", "PX")
    assert g.returncode == 0, g.stdout + g.stderr
    assert evidence_file(tmp_path).endswith("-preseq.json"), evidence_file(tmp_path)


def test_seq_is_unique_under_concurrent_writers_and_follows_the_largest_present(make_clone, tmp_path):
    """Four `suite` runs started at once (plain suites share the machine lock) get four distinct seq values, each also
    the file-name prefix; the next run is 1 + the largest seq present, also when that seq was planted."""
    clone, check = bed(make_clone, tmp_path)
    env = clone_env(tmp_path)
    procs = [subprocess.Popen([str(clone / "orchestra" / "bin" / "run"), "python", "tests/check.py", "suite", "ordprobe"],
                              cwd=clone, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
             for _ in range(4)]
    outs = [p.communicate(timeout=300)[0] for p in procs]
    assert all(p.returncode == 0 for p in procs), outs
    recs = [json.loads(f.read_text()) for f in files(tmp_path)]
    seqs = sorted(r.get("seq") for r in recs if isinstance(r.get("seq"), int))
    assert len(recs) == 4 and len(seqs) == 4 and len(set(seqs)) == 4, seqs
    assert sorted(seq_of_name(f.name) for f in files(tmp_path)) == seqs
    planted = dict(recs[0], seq=seqs[-1] + 50)
    (files(tmp_path)[0].parent / f"{planted['seq']:010d}-planted.json").write_text(json.dumps(planted))
    p = check("suite", "ordprobe")
    assert p.returncode == 0, p.stdout + p.stderr
    newest = max(json.loads(f.read_text()).get("seq", 0) for f in files(tmp_path))
    assert newest == planted["seq"] + 1, (newest, planted["seq"])
