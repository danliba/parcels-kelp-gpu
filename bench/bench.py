"""Benchmark case 1 driver (P2b-T4; gates.yaml P2b G0.3).  Stdlib driver; run it with orchestra/bin/run python.

  run    one (contender, N) pair under `orchestra/bin/lock.py machine --exclusive --`; writes <json-dir>/<contender>_<N>.json
  sweep  the counts in order for ONE contender; stops at the first N that exceeds the wall limit, is killed / out of
         memory, or exits non-zero (that run is recorded, then the sweep returns; run the next contender yourself)

Contenders: parcels_stock (oracle env, 1 core), kelp (oracle env, all cores), fork_cpu (default env; wired, not part of G0.3),
fork_gpu (NOT AVAILABLE until Phase 4: refuses to run).
Case: W10 = 10 real days, dt 1200 s (720 steps), RK4 3-D, output every 4 h. ns per particle-step = execute_s / (N x steps).
"""
import argparse, glob, json, os, platform, resource, signal, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
BIN = REPO / "orchestra" / "bin"
RUNS = Path("/home/danliba/bench-runs")
DT = 1200.0
COUNTS = [1000, 10000, 100000, 1000000, 2000000]
CONTENDERS = {
    "parcels_stock": {"launcher": "run-oracle", "threads": "1"},
    "kelp": {"launcher": "run-oracle", "threads": "all"},
    "fork_cpu": {"launcher": "run", "threads": "default"},
    "fork_gpu": None,
}


def sh(cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60, **kw).stdout.strip()
    except Exception:
        return None


def env_block(contender):
    cpu = None
    for line in open("/proc/cpuinfo"):
        if line.startswith("model name"):
            cpu = line.split(":", 1)[1].strip(); break
    gov = None
    p = "/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"
    if os.path.exists(p):
        gov = open(p).read().strip()
    meminfo = {l.split(":")[0]: l.split(":")[1].strip() for l in open("/proc/meminfo")}
    wsl = None
    for f in glob.glob("/mnt/c/Users/*/.wslconfig"):
        try:
            wsl = {"path": f, "text": open(f).read()}
        except Exception:
            pass
    return {
        "cpu_model": cpu, "governor": gov if gov else "not readable (WSL2)", "nproc": os.cpu_count(),
        "memory_limit": wsl if wsl else {"wslconfig": "not readable", "MemTotal": meminfo.get("MemTotal"),
                                         "SwapTotal": meminfo.get("SwapTotal")},
        "kernel": platform.release(),
        "fork_commit": sh(["git", "rev-parse", "HEAD"], cwd=REPO),
        "fork_dirty": bool(sh(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO)),
        "machine_lock": "held exclusive via orchestra/bin/lock.py machine --exclusive for the worker command",
        "clock": "perf_counter",
        "package_versions": "in worker.json fields 'versions' (merged below as worker.versions), per env",
    }


def thread_env(contender):
    e = dict(os.environ)
    mode = CONTENDERS[contender]["threads"]
    if mode == "1":
        for k in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
            e[k] = "1"
    elif mode == "all":
        e["NUMBA_NUM_THREADS"] = str(os.cpu_count())
    return e


def run_one(contender, n, days, json_dir, wall_limit_s):
    if CONTENDERS.get(contender) is None:
        sys.exit("fork_gpu: not available until Phase 4 (the GPU build does not exist yet); G0.3 sweeps parcels_stock and kelp only")
    sys.path.insert(0, str(HERE))
    import release
    out_dir = RUNS / contender / str(n)
    out_dir.mkdir(parents=True, exist_ok=True)
    Path(json_dir).mkdir(parents=True, exist_ok=True)
    rel_path = release.write_release(n, out_dir)
    n_steps = int(days * 86400 / DT)
    worker_json = out_dir / "worker.json"
    if worker_json.exists():
        worker_json.unlink()
    cmd = [sys.executable, str(BIN / "lock.py"), "machine", "--exclusive", "--",
           "timeout", "-s", "KILL", str(int(wall_limit_s)),
           str(BIN / CONTENDERS[contender]["launcher"]), "python", str(HERE / "worker.py"),
           "--contender", contender, "--release", rel_path, "--days", str(days), "--out-dir", str(out_dir)]
    print("[bench] cmd:", " ".join(cmd), flush=True)
    t0 = time.perf_counter()
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    with open(out_dir / "run.log", "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=REPO, env=thread_env(contender),
                                start_new_session=True)
        rc = proc.wait()
    total = time.perf_counter() - t0
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    # ru_maxrss of RUSAGE_CHILDREN is the largest RSS of any single waited-for descendant (kB on Linux); the worker is the
    # only large process (numba threads and parcels both run in-process), so this is the peak RSS of the run process tree.
    peak_kb = r1.ru_maxrss
    if rc == 0:
        status = "ok"
    elif rc in (124, -9, 137):
        status = "timeout_or_killed"   # timeout -s KILL gives 137; an OOM kill also gives -9 / 137: see run.log and dmesg
    else:
        status = "error"
    worker = json.load(open(worker_json)) if worker_json.exists() else {}
    execute = worker.get("execute_s")
    out = {
        "contender": contender, "N": n, "days": days, "n_steps": n_steps, "dt_s": DT,
        "case": "bench case 1: W10, RK4 3-D, dt 1200 s, output every 4 h, 30 release points round-robin at 300 m, seed 20131001",
        "wall_total_s": total, "setup_s": worker.get("setup_s"), "execute_s": execute, "output_s": worker.get("output_s"),
        "import_s": worker.get("import_s"), "worker_wall_s": worker.get("worker_wall_s"),
        "ns_per_particle_step": (execute * 1e9 / (n * n_steps)) if execute else None,
        "peak_rss_kb": peak_kb, "peak_rss_gb": peak_kb / 1048576.0,
        "n_alive": worker.get("n_alive"), "n_deleted": worker.get("n_deleted"),
        "exit_code": rc, "status": status, "wall_limit_s": wall_limit_s,
        "release_file": rel_path, "run_dir": str(out_dir), "log": str(out_dir / "run.log"),
        "worker": worker, "environment": env_block(contender),
        "thread_env": {k: thread_env(contender).get(k) for k in
                       ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")},
    }
    jp = Path(json_dir) / f"{contender}_{n}.json"
    json.dump(out, open(jp, "w"), indent=1)
    print(f"[bench] {contender} N={n}: {status} rc={rc} execute_s={execute} peak_rss_gb={out['peak_rss_gb']:.2f} -> {jp}")
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "sweep"):
        p = sub.add_parser(name)
        p.add_argument("--contender", required=True, choices=list(CONTENDERS))
        p.add_argument("--json-dir", required=True)
        p.add_argument("--days", type=int, default=10)
        p.add_argument("--wall-limit-s", type=float, default=7200.0)
        if name == "run":
            p.add_argument("--n", type=int, required=True)
        else:
            p.add_argument("--counts", type=int, nargs="+", default=COUNTS)
    a = ap.parse_args()
    if a.cmd == "run":
        sys.exit(0 if run_one(a.contender, a.n, a.days, a.json_dir, a.wall_limit_s)["status"] == "ok" else 1)
    for n in a.counts:
        if run_one(a.contender, n, a.days, a.json_dir, a.wall_limit_s)["status"] != "ok":
            print(f"[bench] sweep of {a.contender} stopped at N={n}")
            sys.exit(1)


main()
