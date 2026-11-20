"""G0.7: import isolation. In a scratch clone ("worktree") with a deliberately different src/, check.py imports that
clone's parcels; with the main checkout's src/ forced first on sys.path the suite refuses to run; the clone run writes
its results JSON and attempts entry (scratch ORCHESTRA_RESULTS); a separate test checks that the DEFAULT results path
resolves to ~/.orchestra-results/ without writing there."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from p0lib import REPO, clone_env, run, write_probe

MARKER = "g07-scratch-worktree-marker"
PROBE = '''
import json, os
def test_where_is_parcels():
    import parcels
    with open(os.environ["IMPORT_PROBE_OUT"], "w") as f:
        json.dump({"file": parcels.__file__, "marker": getattr(parcels, "ORCHESTRA_G07_MARKER", None)}, f)
'''


def deviate(clone: Path):
    """Deliberately different src/: the clone's parcels package is replaced by a tiny stand-in carrying a marker
    (importing the real fork takes about 9 s on this machine, and the plugin check is about paths, not contents)."""
    pkg = clone / "src" / "parcels"
    for child in list(pkg.iterdir()):
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    (pkg / "__init__.py").write_text(f'ORCHESTRA_G07_MARKER = "{MARKER}"\n')


def fake_main_src(tmp_path: Path) -> Path:
    """Stand-in for the main checkout's src/ (another tree that also provides a `parcels` package)."""
    src = tmp_path / "main_src"
    (src / "parcels").mkdir(parents=True)
    (src / "parcels" / "__init__.py").write_text("ORCHESTRA_G07_MARKER = 'main'\n")
    return src


def test_worktree_imports_its_own_src_and_writes_results(make_clone, tmp_path):
    clone = make_clone()
    deviate(clone)
    write_probe(clone, "importprobe", PROBE)
    out = tmp_path / "probe.json"
    env = clone_env(tmp_path, IMPORT_PROBE_OUT=out, ORCHESTRA_FORK_PACKAGE="parcels")
    p = run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", "suite", "importprobe", "--task", "G07-T",
             "--budget", "3"], clone, env=env)
    assert p.returncode == 0, p.stdout + p.stderr
    probe = json.loads(out.read_text())
    assert Path(probe["file"]).resolve().is_relative_to((clone / "src").resolve()), probe
    assert probe["marker"] == MARKER                       # the deviating src of the clone, not the main checkout's
    assert not Path(probe["file"]).resolve().is_relative_to((REPO / "src").resolve())
    assert (clone / "src" / "parcels" / "__init__.py").read_text().count("ORCHESTRA_G07_MARKER") == 1
    results = sorted((tmp_path / "results" / "importprobe").glob("*.json"))
    assert len(results) == 1, p.stdout
    data = json.loads(results[0].read_text())
    assert data["exitstatus"] == 0 and [t["outcome"] for t in data["tests"]] == ["passed"]
    attempts = [json.loads(line) for line in (tmp_path / "results" / "attempts.jsonl").read_text().splitlines()]
    assert len(attempts) == 1 and attempts[0]["task"] == "G07-T" and attempts[0]["passed"] is True
    assert not (clone / "results").exists()


def test_main_src_forced_first_makes_the_suite_refuse(make_clone, tmp_path):
    clone = make_clone()
    deviate(clone)
    write_probe(clone, "importprobe", PROBE)
    out = tmp_path / "probe.json"
    main_src = fake_main_src(tmp_path)
    env = clone_env(tmp_path, IMPORT_PROBE_OUT=out, ORCHESTRA_WORKTREE=clone, ORCHESTRA_MAIN=REPO,
                    PYTHONPATH=main_src, ORCHESTRA_FORK_PACKAGE="parcels")
    p = run([sys.executable, "tests/check.py", "suite", "importprobe", "--task", "G07-T", "--budget", "3"], clone,
            env=env)
    text = p.stdout + p.stderr
    assert p.returncode != 0, text
    assert "imported from" in text and str(main_src.resolve()) in text, text
    assert not out.exists(), "the probe test must not have run"
    results = sorted((tmp_path / "results" / "importprobe").glob("*.json"))
    for r in results:                                      # if a results file is written it must show no passed test
        assert not [t for t in json.loads(r.read_text())["tests"] if t["outcome"] == "passed"]


def test_default_results_path_is_home_orchestra_results_and_not_written(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("ORCHESTRA_RESULTS", "ORCHESTRA_RESULTS_FILE")}
    home_dir = Path.home() / ".orchestra-results"
    before = sorted(str(p) for p in home_dir.rglob("*")) if home_dir.exists() else None
    code = "import sys; sys.path.insert(0, 'tests'); import check; print(check.RESULTS)"
    p = subprocess.run([sys.executable, "-I", "-c", code], cwd=REPO, env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    # -I drops cwd from sys.path, so tests/ is added explicitly above; ORCHESTRA_* env vars are still read
    resolved = Path(p.stdout.strip().splitlines()[-1])
    assert resolved == home_dir
    assert REPO not in resolved.parents
    after = sorted(str(p_) for p_ in home_dir.rglob("*")) if home_dir.exists() else None
    assert before == after, "resolving the default path must not write"
