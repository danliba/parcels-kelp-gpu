# ============================================================================================ checkpoint (P3-B2b)
_SOA_FIELDS: tuple[str, ...] = ("particle_id", "lon", "lat", "z", "t_release", "kelp_status", "failure_reason", "slot_state",
                                "elem", "state")
_SOA_DTYPES = {"particle_id": np.int64, "lon": np.float64, "lat": np.float64, "z": np.float64, "t_release": np.float64,
               "kelp_status": np.int8, "failure_reason": np.int8, "slot_state": np.uint8, "elem": np.int32, "state": np.int32}
_QUEUE_FIELDS: tuple[str, ...] = ("particle_id", "lon", "lat", "z", "t_release")
_QUEUE_DTYPES = {"particle_id": np.int64, "lon": np.float64, "lat": np.float64, "z": np.float64, "t_release": np.float64}
_POS_KEYS: tuple[str, ...] = ("x", "y", "z")


def _sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_checkpoint(pset, path: str | PathLike, *, overwrite: bool = False) -> str:
    """Write a checkpoint of a set that has run on the KELP path (MERGE_SPEC v1.34 CK1-CK10). Atomic: a temporary file in the
    target directory, flushed and fsync'ed, then ``os.replace``d onto the path."""
    import parcels

    run = vars(pset).get("_kelp")
    if run is None:
        raise ValueError("write_checkpoint: this ParticleSet has not run on the KELP path (a set that never ran is its own "
                         "restart; MERGE_SPEC v1.34 CK1)")
    target = os.fspath(path)
    if not str(target).endswith(".npz"):
        raise ValueError(f"write_checkpoint: the checkpoint path {target!r} must have the suffix '.npz' (MERGE_SPEC v1.34 CK10)")
    if os.path.exists(target) and not overwrite:
        raise ValueError(f"write_checkpoint: {target!r} exists (pass overwrite=True to replace it atomically; MERGE_SPEC "
                         f"v1.34 CK10)")
    data = pset._data
    for name, arr in data.items():
        if np.asarray(arr).dtype.kind == "O":
            raise ValueError(f"write_checkpoint: particle variable {name!r} has object dtype, which a checkpoint cannot hold "
                             f"(MERGE_SPEC v1.34 CK6)")
    pos64 = vars(pset).get("_pos64")
    if pos64 is None or any(k not in pos64 for k in _POS_KEYS):
        raise ValueError("write_checkpoint: the set has no float64 release positions (_pos64, MERGE_SPEC v1.24 K8)")

    clock = kelp_run_clock(pset)
    q = kelp_release_queue(pset)
    soa = run.soa
    cfg = run.config
    mesh_path = str(cfg.mesh_path)
    ds = run.ds

    def source_of(name):
        try:
            src = ds[name].encoding.get("source")
        except Exception:                                                                      # noqa: BLE001
            return None
        return None if src is None else str(src)

    members: dict[str, np.ndarray] = {
        "clock_f8": np.array([clock.t_run_start, clock.dt, clock.t], dtype=np.float64),
        "clock_i8": np.array([clock.step_next, clock.next_id, clock.capacity, clock.lookahead_steps], dtype=np.int64),
        "file_times": np.array(run.file_times, dtype=np.float64),
    }
    for f in _SOA_FIELDS:
        members[f"soa__{f}"] = np.array(getattr(soa, f), copy=True)
    for f in _QUEUE_FIELDS:
        members[f"queue__{f}"] = np.array(getattr(q, f), copy=True)
    for name, arr in data.items():
        members[f"pdata__{name}"] = np.array(arr, copy=True)
    for k in _POS_KEYS:
        members[f"pos64__{k}"] = np.array(pos64[k], dtype=np.float64, copy=True)
    meta = {
        "format": CHECKPOINT_FORMAT,
        "version": CHECKPOINT_VERSION,
        "created_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "parcels_version": parcels.__version__,
        "parcels_fork_commit": parcels_fork_commit(),
        "config": {"mesh_path": mesh_path, "w_source": str(cfg.w_source.value), "w_surface": str(cfg.w_surface.value),
                   "w_file": None if cfg.w_file is None else str(cfg.w_file), "on_exhausted": str(cfg.on_exhausted)},
        "mesh_source": str(run.mesh_source),
        "mesh_sha256": _sha256_of(mesh_path),
        "mesh_size": int(os.path.getsize(mesh_path)),
        "fieldset_sources": {"U": source_of("U"), "V": source_of("V")},
        "pclass_variables": [[v.name, np.dtype(v.dtype).str, v.to_write] for v in pset._pclass.variables],
        "members": ["meta", *members],
    }
    members_out = {"meta": np.array(json.dumps(meta)), **members}

    directory = os.path.dirname(os.path.abspath(target))
    fd, tmp = tempfile.mkstemp(prefix=".kelp-checkpoint-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as fh:
            np.savez(fh, **members_out)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return target


def _member(z, name: str, dtype=None, ndim: int | None = None, length: int | None = None) -> np.ndarray:
    if name not in z.files:
        raise ValueError(f"read_checkpoint: member {name!r} is missing (MERGE_SPEC v1.34 CK10)")
    arr = z[name]
    if dtype is not None and arr.dtype != np.dtype(dtype):
        raise ValueError(f"read_checkpoint: member {name!r} has dtype {arr.dtype}, expected {np.dtype(dtype)} (MERGE_SPEC v1.34 CK10)")
    if ndim is not None and arr.ndim != ndim:
        raise ValueError(f"read_checkpoint: member {name!r} has {arr.ndim} dimension(s), expected {ndim}")
    if length is not None and (arr.ndim < 1 or arr.shape[0] != length):
        raise ValueError(f"read_checkpoint: member {name!r} has length {arr.shape[0] if arr.ndim else None}, expected {length}")
    return arr


def read_checkpoint(path: str | PathLike) -> KelpCheckpoint:
    """Read and check a checkpoint file (MERGE_SPEC v1.34 CK9, CK10, CK11 (1)). ValueError naming what is wrong."""
    from parcels.kelp.run._run import KelpParticleSoA

    p = os.fspath(path)
    if not os.path.exists(p):
        raise ValueError(f"read_checkpoint: {p!r} does not exist")
    try:
        z = np.load(p, allow_pickle=False)
    except Exception as exc:                                                                   # noqa: BLE001
        raise ValueError(f"read_checkpoint: {p!r} is not a readable checkpoint (.npz) file: {type(exc).__name__}: {exc}") from exc
    with z:
        if "meta" not in z.files:
            raise ValueError("read_checkpoint: member 'meta' is missing (MERGE_SPEC v1.34 CK10)")
        raw = z["meta"]
        if raw.shape != () or raw.dtype.kind != "U":
            raise ValueError("read_checkpoint: member 'meta' must be a 0-d unicode array")
        try:
            meta = json.loads(str(raw))
        except ValueError as exc:
            raise ValueError(f"read_checkpoint: member 'meta' is not valid JSON: {exc}") from exc
        if not isinstance(meta, dict) or meta.get("format") != CHECKPOINT_FORMAT:
            raise ValueError(f"read_checkpoint: the file format is {meta.get('format') if isinstance(meta, dict) else None!r}, "
                             f"expected {CHECKPOINT_FORMAT!r} (MERGE_SPEC v1.34 CK9)")
        ver = meta.get("version")
        if isinstance(ver, bool) or not isinstance(ver, int) or ver != CHECKPOINT_VERSION:
            raise ValueError(f"read_checkpoint: the checkpoint version is {ver!r}, this reader reads version "
                             f"{CHECKPOINT_VERSION} only (MERGE_SPEC v1.34 CK9)")
        for key in ("config", "mesh_source", "mesh_sha256", "mesh_size", "fieldset_sources", "pclass_variables", "members",
                    "created_utc", "parcels_version", "parcels_fork_commit"):
            if key not in meta:
                raise ValueError(f"read_checkpoint: meta key {key!r} is missing (MERGE_SPEC v1.34 CK7, CK9)")
        for m in meta["members"]:
            if m not in z.files:
                raise ValueError(f"read_checkpoint: member {m!r} listed in meta is missing from the file (MERGE_SPEC v1.34 CK10)")

        f8 = _member(z, "clock_f8", np.float64, 1, 3)
        i8 = _member(z, "clock_i8", np.int64, 1, 4)
        file_times = _member(z, "file_times", np.float64, 1)
        capacity = int(i8[2])
        soa = KelpParticleSoA(**{f: np.array(_member(z, f"soa__{f}", _SOA_DTYPES[f], 1, capacity), copy=True)
                                 for f in _SOA_FIELDS})
        qlen = _member(z, "queue__particle_id", np.int64, 1).shape[0]
        queue = ReleaseQueue(**{f: np.array(_member(z, f"queue__{f}", _QUEUE_DTYPES[f], 1, qlen), copy=True)
                                for f in _QUEUE_FIELDS})
        pnames = [m[len("pdata__"):] for m in meta["members"] if m.startswith("pdata__")]
        pdata = {n: np.array(_member(z, f"pdata__{n}"), copy=True) for n in pnames}
        for n, a in pdata.items():
            if a.dtype.kind == "O" or a.ndim < 1:
                raise ValueError(f"read_checkpoint: member 'pdata__{n}' has an unusable dtype / shape")
        if "particle_id" not in pdata:
            raise ValueError("read_checkpoint: member 'pdata__particle_id' is missing (MERGE_SPEC v1.34 CK6)")
        npart = pdata["particle_id"].shape[0]
        for n, a in pdata.items():
            if a.shape[0] != npart:
                raise ValueError(f"read_checkpoint: member 'pdata__{n}' has length {a.shape[0]}, expected {npart}")
        pos64 = {k: np.array(_member(z, f"pos64__{k}", np.float64, 1, npart), copy=True) for k in _POS_KEYS}
        t_run_start, dt, t = (float(x) for x in f8)
        clock = KelpRunClock(t_run_start=t_run_start, dt=dt, t=t, step_next=int(i8[0]), next_id=int(i8[1]),
                             capacity=capacity, lookahead_steps=int(i8[3]))
        return KelpCheckpoint(meta=meta, clock=clock, file_times=np.array(file_times, copy=True), soa=soa, queue=queue,
                              particle_data=pdata, pos64=pos64)


def resume_from_checkpoint(fieldset, pclass, path: str | PathLike, *, mesh_path: str | PathLike | None = None):
    """Resume from a checkpoint (MERGE_SPEC v1.34 CK11, OPEN-38 (a)): a new ParticleSet on the KELP path, whose next
    ``execute`` continues at step_next. The environment variables of v1.25 C1 are not read."""
    from parcels._core.particleset import ParticleSet
    from parcels.kelp.run._run import _resumed_run, resolve_run_config

    ck = read_checkpoint(path)                                                                  # (1)
    meta = ck.meta
    saved = [(str(v[0]), np.dtype(v[1]), v[2]) for v in meta["pclass_variables"]]               # (2)
    now = [(v.name, np.dtype(v.dtype), v.to_write) for v in pclass.variables]
    saved_by, now_by = {n: (d, w) for n, d, w in saved}, {n: (d, w) for n, d, w in now}
    for n, _, _ in now:
        if n not in saved_by:
            raise ValueError(f"resume_from_checkpoint: particle class Variable {n!r} is not in the checkpoint's class "
                             f"(MERGE_SPEC v1.34 CK11 (2))")
    for n, _, _ in saved:
        if n not in now_by:
            raise ValueError(f"resume_from_checkpoint: the checkpoint's Variable {n!r} is not in the particle class "
                             f"(MERGE_SPEC v1.34 CK11 (2))")
    for n, d, w in now:
        if saved_by[n] != (d, w):
            raise ValueError(f"resume_from_checkpoint: Variable {n!r} is {d}, to_write={w!r} in the particle class but "
                             f"{saved_by[n][0]}, to_write={saved_by[n][1]!r} in the checkpoint (MERGE_SPEC v1.34 CK11 (2))")
    if [n for n, _, _ in now] != [n for n, _, _ in saved]:
        raise ValueError(f"resume_from_checkpoint: the particle class Variables are in another order "
                         f"({[n for n, _, _ in now]} vs {[n for n, _, _ in saved]}; MERGE_SPEC v1.34 CK11 (2))")

    cfg_meta = meta["config"]                                                                   # (3)
    use_mesh = os.fspath(mesh_path) if mesh_path is not None else str(cfg_meta["mesh_path"])
    if not os.path.isfile(use_mesh):
        raise ValueError(f"resume_from_checkpoint: the mesh file {use_mesh!r} does not exist (MERGE_SPEC v1.34 CK11 (3))")
    if os.path.getsize(use_mesh) != int(meta["mesh_size"]):
        raise ValueError(f"resume_from_checkpoint: the mesh file {use_mesh!r} has size {os.path.getsize(use_mesh)} bytes, the "
                         f"checkpoint recorded mesh_size {int(meta['mesh_size'])}")
    digest = _sha256_of(use_mesh)
    if digest != meta["mesh_sha256"]:
        raise ValueError(f"resume_from_checkpoint: the mesh file {use_mesh!r} has mesh_sha256 {digest}, the checkpoint "
                         f"recorded {meta['mesh_sha256']}")
    config = resolve_run_config({**cfg_meta, "mesh_path": use_mesh})
    run = _resumed_run(fieldset, ck, config, str(meta["mesh_source"]), path)                    # (3), (4)

    ngrids = len(fieldset.gridset)                                                              # (5)
    ei = ck.particle_data.get("ei")
    if ei is None or ei.ndim != 2 or ei.shape[1] != ngrids:
        raise ValueError(f"resume_from_checkpoint: the checkpoint's 'ei' (shape {None if ei is None else ei.shape}) does not "
                         f"match the fieldset's {ngrids} grid(s)")
    pset = ParticleSet(fieldset=fieldset, pclass=pclass)
    pset._data = {n: np.array(a, copy=True) for n, a in ck.particle_data.items()}
    pset._pos64 = {k: np.array(v, copy=True) for k, v in ck.pos64.items()}
    pset._kelp = run
    return pset
