"""PW5 per-cell tables (MERGE_SPEC v1.76 PW5, AS1; P5-T4i). Exact: the table value equals the in-kernel expression bitwise at every cell.

`parcels.gpu.cuda._probes.pw5_table_mismatches(mesh)` returns {"node_sc": int, "elem_geom": int, "elem_n": int}, the number of entries that
differ bitwise; every count is 0. The plan's static bytes (GridBackend.static_bytes of the host step mesh, the accessor the plan test uses
through parcels.gpu.backend.interfaces.resolve_grid_backend) hold the three tables as "pw5.<table>" with rows * width * itemsize bytes.
"""
import numpy as np

import _gpulib as G
import p2lib

TABLES = ("node_sc", "elem_geom", "elem_n")
# table -> (rows from, entries per row, bytes per entry): MERGE_SPEC v1.76 AS1
SHAPE = {"node_sc": ("nodes", 2, 8), "elem_geom": ("elems", 22, 8), "elem_n": ("elems", 1, 4)}


def test_pw5_every_table_entry_equals_the_inline_expression_bitwise_on_the_peru_mesh():
    from parcels.gpu.cuda import _probes
    counts = _probes.pw5_table_mismatches(G.gpu_step_mesh())
    assert isinstance(counts, dict) and set(counts) == set(TABLES), f"pw5_table_mismatches keys {sorted(counts)}, expected {sorted(TABLES)}"
    for name in TABLES:
        assert counts[name] == 0, f"PW5 table {name}: {counts[name]} entries differ bitwise from the in-kernel expression (expected 0)"


def test_pw5_the_plan_static_bytes_include_the_three_tables():
    import parcels.gpu.backend.interfaces as bi
    import parcels.gpu.step.interfaces as si
    host = si.build_step_mesh(p2lib.get_mesh())
    static = dict(bi.resolve_grid_backend("nemo").static_bytes(host))
    hm = host.search.hash_mesh
    rows = {"nodes": int(np.asarray(hm.nodes_lat).shape[0]), "elems": int(np.asarray(hm.elem_nodes).shape[0])}
    for name, (src, width, size) in SHAPE.items():
        key = f"pw5.{name}"
        assert key in static, f"the plan's static bytes lack {key} (keys: {sorted(static)})"
        assert static[key] == rows[src] * width * size, f"{key}: {static[key]} B, expected {rows[src] * width * size} B"
