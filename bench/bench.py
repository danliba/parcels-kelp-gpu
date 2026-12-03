"""Benchmark case 1 driver (P2b-T4; gates.yaml P2b G0.3).  Stdlib driver; run it with orchestra/bin/run python.

  run    one (contender, N) pair under `orchestra/bin/lock.py machine --exclusive --`; writes <json-dir>/<contender>_<N>.json
  sweep  the counts in order for ONE contender; stops at the first N that exceeds the wall limit, is killed / out of
         memory, or exits non-zero (that run is recorded, then the sweep returns; run the next contender yourself)

Contenders: parcels_stock (oracle env, 1 core), kelp (oracle env, all cores), fork_cpu (default env; wired, not part of G0.3),
wyatt_gpu (P4-W2: Wyatt's fork in the WF3 env, torch on CUDA, NoPrefetcher; same locks as fork_gpu),
fork_gpu (default env, PARCELS_KELP_DEVICE=cuda; the worker command runs under the machine lock (exclusive) and the gpu lock;
G4.6, MERGE_SPEC v1.61 BR2-BR4).
  crossover  the CPU / GPU crossover N of G4.6 (BR3) from the JSON files of a --json-dir.
Case: W10 = 10 real days, dt 1200 s (720 steps), RK4 3-D, output every 4 h. ns per particle-step = execute_s / (N x steps).
"""
import argparse, glob, json, os, platform, re, resource, signal, subprocess, sys, time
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
    "fork_gpu": {"launcher": "run", "threads": "default", "gpu": True},
    # P4-W2: Wyatt Sieminski's fork (D-147, D-153): the WF3 env's own python, outside the repo; thin adapter in worker.py
    "wyatt_gpu": {"launcher": "wyatt-env", "threads": "default", "gpu": True, "wyatt": True},
}
WYATT_ENV = Path("/home/danliba/parcels-wyatt-env")
WYATT_SRC = "/home/danliba/parcels-wyatt/src"
B1_CAPACITY = 2_500_000                        # the GPU build's default capacity (AS2); a larger N sets PARCELS_KELP_CAPACITY
PHASE4_TASKS = ("P4-B", "P4-I")                # BR4: the BUILD tasks whose agents are listed in the environment block


def sh(cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60, **kw).stdout.strip()
    except Exception:
        return None


def model_ids():
    """BR4: (agent, model, task id) of the Phase 4 BUILD tasks, read from the heading of each brief
    ("# P4-I1b - integration-engineer (sonnet, high)"). The briefs name the model class; an exact model id is recorded only
    where a task report states one (none of the P4 reports does), so ``model_id`` is None otherwise."""
    out = []
    for f in sorted((REPO / "orchestra" / "briefs").glob("P4-*.md")):
        if not f.name.startswith(PHASE4_TASKS):
            continue
        head = f.read_text().splitlines()[0] if f.stat().st_size else ""
        m = re.match(r"#\s*(P4-\S+)\s+\S+\s+(\S+)\s*\(([^)]*)\)", head)
        if m:
            out.append({"task": m.group(1), "agent": m.group(2), "model_class": m.group(3).split(",")[0].strip(),
                        "model_id": None, "source": f.name})
    return out


def _smi_cuda_version():
    out = sh(["nvidia-smi"])
    m = re.search(r"CUDA Version:\s*([0-9.]+)", out or "")
    return m.group(1) if m else None


def gpu_env_block():
    """BR4 additions for a GPU run: GPU name, VRAM total, NVIDIA driver, CUDA driver API version, the nvidia-* wheel versions,
    numba, numba-cuda, numpy, host MemTotal / SwapTotal, locks. Read from nvidia-smi and package metadata, so the driver process
    creates no CUDA context."""
    from importlib import metadata
    smi = sh(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"])
    name = vram = driver = None
    if smi:
        parts = [x.strip() for x in smi.splitlines()[0].split(",")]
        if len(parts) == 3:
            name, vram, driver = parts[0], int(float(parts[1])) * 1024 * 1024, parts[2]
    pk = {}
    for dist in metadata.distributions():
        n = (dist.metadata["Name"] or "").lower()
        if n.startswith("nvidia-") or n in ("numba", "numba-cuda", "numpy", "cuda-python", "cuda-bindings"):
            pk[n] = dist.version
    meminfo = {l.split(":")[0]: l.split(":")[1].strip() for l in open("/proc/meminfo")}
    return {"gpu_name": name, "vram_total_bytes": vram, "nvidia_driver": driver, "cuda_driver_api_version": _smi_cuda_version(),
            "wheel_versions": dict(sorted(pk.items())), "MemTotal": meminfo.get("MemTotal"), "SwapTotal": meminfo.get("SwapTotal"),
            "locks": "machine lock (exclusive) and gpu lock held via orchestra/bin/lock.py for the worker command"}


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
    block = {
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
    if CONTENDERS[contender].get("gpu"):
        block["machine_lock"] = "held exclusive via orchestra/bin/lock.py machine --exclusive, then the gpu lock, for the worker command"
        block["gpu"] = gpu_env_block()
        block["agents"] = model_ids()
    if CONTENDERS[contender].get("wyatt"):
        block["fork_commit"] = sh(["git", "-C", "/home/danliba/parcels-wyatt", "rev-parse", "HEAD"])
        block["fork_dirty"] = bool(sh(["git", "-C", "/home/danliba/parcels-wyatt", "status", "--porcelain", "--untracked-files=no"]))
        block["bench_repo_commit"] = sh(["git", "rev-parse", "HEAD"], cwd=REPO)
        block["wyatt_env"] = {"manifest": str(WYATT_ENV / "pixi.toml"), "PYTHONPATH": WYATT_SRC,
                              "torch_cuda_versions": "in worker.versions (torch, torch_cuda, device_name, fork_sha)"}
    return block


def thread_env(contender, n=None, jit_cache="default", out_dir=None):
    e = dict(os.environ)
    if CONTENDERS[contender].get("wyatt"):               # WF3: the fork from source via PYTHONPATH, no CuPy, no KELP device env
        e["PYTHONPATH"] = WYATT_SRC
        e["ORCHESTRA_GPU_LOCK"] = "held"
        return e
    if CONTENDERS[contender].get("gpu"):                 # fork_gpu: the GPU build, the gpu lock held by the wrapper command
        e["PARCELS_KELP_DEVICE"] = "cuda"
        e["ORCHESTRA_GPU_LOCK"] = "held"
        if n is not None and n > 2_000_000:              # B1: 2.0 M peak + 25 %; larger sets size their own capacity (AS2)
            e["PARCELS_KELP_CAPACITY"] = str(-(-n * 5 // 4))
        if jit_cache == "cold" and out_dir is not None:  # SU1: a fresh, empty numba cache (a separate process from the warm run)
            e["NUMBA_CACHE_DIR"] = str(Path(out_dir) / "numba_cache_cold")
        elif jit_cache == "warm":
            e["NUMBA_CACHE_DIR"] = str(RUNS / "numba_cache_fork_gpu_warm")
    mode = CONTENDERS[contender]["threads"]
    if mode == "1":
        for k in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
            e[k] = "1"
    elif mode == "all":
        e["NUMBA_NUM_THREADS"] = str(os.cpu_count())
    return e


def launcher_cmd(contender):
    """The interpreter command of a contender's worker: orchestra/bin/<launcher> python, or (wyatt_gpu) the WF3 env's python."""
    if CONTENDERS[contender].get("wyatt"):
        return [str(WYATT_ENV / ".pixi" / "envs" / "default" / "bin" / "python")]
    return [str(BIN / CONTENDERS[contender]["launcher"]), "python"]


def run_one(contender, n, days, json_dir, wall_limit_s, jit_cache="default"):
    gpu = bool(CONTENDERS[contender].get("gpu"))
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
    lock_prefix = [sys.executable, str(BIN / "lock.py"), "machine", "--exclusive", "--"]
    if gpu:                                              # CX4: machine lock first, then the gpu lock (MP2)
        lock_prefix += [sys.executable, str(BIN / "lock.py"), "gpu", "--"]
    cmd = lock_prefix + ["timeout", "-s", "KILL", str(int(wall_limit_s)),
           *launcher_cmd(contender), str(HERE / "worker.py"),
           "--contender", contender, "--release", rel_path, "--days", str(days), "--out-dir", str(out_dir)]
    env = thread_env(contender, n, jit_cache, out_dir)
    print("[bench] cmd:", " ".join(cmd), flush=True)
    t0 = time.perf_counter()
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    with open(out_dir / "run.log", "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=REPO, env=env,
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
        "thread_env": {k: env.get(k) for k in
                       ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")},
    }
    if gpu:                                              # G4.6 fields of BR3 that the worker measured (all durations perf_counter)
        out["jit_cache"] = {"mode": jit_cache, "NUMBA_CACHE_DIR": env.get("NUMBA_CACHE_DIR")}
        out["capacity_env"] = env.get("PARCELS_KELP_CAPACITY")
        for key in ("k3_setup_s", "setup_split_s", "jit_s", "first_record_s", "execute_loop_s", "ns_per_particle_step_loop",
                    "ledger", "device_wide", "kernel_time", "copy_stream", "prefetch", "plan", "listed_not_evaluated_fraction",
                    "launch_names"):
            out[key] = worker.get(key)
    jp = Path(json_dir) / f"{contender}_{n}.json"
    json.dump(out, open(jp, "w"), indent=1)
    print(f"[bench] {contender} N={n}: {status} rc={rc} execute_s={execute} peak_rss_gb={out['peak_rss_gb']:.2f} -> {jp}")
    return out


def crossover(json_dir):
    """G4.6 (BR3): the smallest N at which fork_gpu's execute_s is below fork_cpu's, and below KELP's all-core execute_s; None where
    no common N has the GPU faster (or a contender has no ok run). Reads <json-dir>/<contender>_<N>.json."""
    def load(c):
        out = {}
        for f in glob.glob(str(Path(json_dir) / f"{c}_*.json")):
            d = json.load(open(f))
            if d.get("status") == "ok" and d.get("execute_s"):
                out[int(d["N"])] = float(d["execute_s"])
        return out
    gpu = load("fork_gpu")
    res = {"fork_gpu_execute_s": gpu}
    for other in ("fork_cpu", "kelp"):
        o = load(other)
        res[f"{other}_execute_s"] = o
        both = sorted(set(gpu) & set(o))
        res[f"crossover_n_vs_{other}"] = next((n for n in both if gpu[n] < o[n]), None)
    return res


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "sweep"):
        p = sub.add_parser(name)
        p.add_argument("--contender", required=True, choices=list(CONTENDERS))
        p.add_argument("--json-dir", required=True)
        p.add_argument("--days", type=int, default=10)
        p.add_argument("--wall-limit-s", type=float, default=7200.0)
        p.add_argument("--jit-cache", choices=["default", "cold", "warm"], default="default",
                       help="fork_gpu: numba cache of the run (cold: a fresh empty directory; warm: a persistent directory, "
                            "run once before; separate processes, SU1)")
        if name == "run":
            p.add_argument("--n", type=int, required=True)
        else:
            p.add_argument("--counts", type=int, nargs="+", default=COUNTS)
    p = sub.add_parser("crossover")
    p.add_argument("--json-dir", required=True)
    a = ap.parse_args()
    if a.cmd == "crossover":
        print(json.dumps(crossover(a.json_dir), indent=1))
        return
    if a.cmd == "run":
        sys.exit(0 if run_one(a.contender, a.n, a.days, a.json_dir, a.wall_limit_s, a.jit_cache)["status"] == "ok" else 1)
    for n in a.counts:
        if run_one(a.contender, n, a.days, a.json_dir, a.wall_limit_s, a.jit_cache)["status"] != "ok":
            print(f"[bench] sweep of {a.contender} stopped at N={n}")
            sys.exit(1)


if __name__ == "__main__":      # guarded (P5-I1) so that bench/case2.py can import this module's environment block
    main()
