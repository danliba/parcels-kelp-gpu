"""Apply one planted defect to a scratch copy (never the repository). Usage: mutate.py <copy dir> <name>"""
import sys
from pathlib import Path

root = Path(sys.argv[1])
name = sys.argv[2]

MUT = {
    # R30 checks only the last record spacing
    "r30_last_only": ("src/parcels/kelp/io/_io.py",
                      "for k in range(spacing.shape[0])\n",
                      "for k in range(spacing.shape[0] - 1, spacing.shape[0])\n"),
    # resume recomputes the capacity (env, else the number of particles in slots) instead of taking it from the file
    "resume_capacity": ("src/parcels/kelp/run/_run.py",
                        "    run.soa = KelpParticleSoA(**{f: np.array(getattr(s, f), copy=True) for f in KelpParticleSoA.__dataclass_fields__})\n",
                        "    _cap = _io.resolve_capacity(max(1, int(np.count_nonzero(s.particle_id >= 0))))\n"
                        "    run.soa = allocate_soa(_cap)\n"
                        "    _m = min(_cap, s.particle_id.shape[0])\n"
                        "    for _f in KelpParticleSoA.__dataclass_fields__:\n"
                        "        getattr(run.soa, _f)[:_m] = getattr(s, _f)[:_m]\n"),
    # checkpoint written straight to the final name (not atomic)
    "nonatomic": ("src/parcels/kelp/io/_io.py",
                  "    directory = os.path.dirname(os.path.abspath(target))\n",
                  "    np.savez(target, **members_out)\n    return target\n    directory = os.path.dirname(os.path.abspath(target))\n"),
    # writer drops the rows of OUTSIDE particles
    "writer_drops_outside": ("src/parcels/_core/particlefile.py",
                             "            columns[kio.OUTPUT_STATUS_COLUMN] = pa.array(status)\n",
                             "            _keep = status != 3\n"
                             "            columns = {k: v.filter(pa.array(_keep)) for k, v in columns.items()}\n"
                             "            status, reason = status[_keep], reason[_keep]\n"
                             "            columns[kio.OUTPUT_STATUS_COLUMN] = pa.array(status)\n"),
    # parallel=True on an unlisted njit function of the step
    "au1_plant": ("src/parcels/gpu/step/_cgrid.py", "@njit(cache=True)\n", "@njit(parallel=True, cache=True)\n"),
    # eager free sweep at the deletion step (SL4 says lazy)
    "eager_free": ("src/parcels/kelp/run/_run.py",
                   "                soa.slot_state[sl[deleted]] = SlotState.RETIRED\n",
                   "                soa.slot_state[sl[deleted]] = SlotState.RETIRED\n"
                   "                from parcels.kelp.io import _io as _io2\n"
                   "                _io2.free_retired(soa)\n"
                   "                run.rebuild_map()\n"),
}

path, old, new = MUT[name]
p = root / path
s = p.read_text()
n = s.count(old)
if name == "au1_plant":
    assert n >= 1, (name, n)
    s = s.replace(old, new, 1)
else:
    assert n == 1, (name, n)
    s = s.replace(old, new)
p.write_text(s)
print(f"planted {name} in {path}")
