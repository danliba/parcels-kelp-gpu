"""P5a G3.2d stock_row_groups (tolerances.yaml P5a.G3.2d; MERGE_SPEC v1.77 AC5, P4-AUDIT I3-1, D-156; v1.39 O1). Exact.

The fork's O1 rule (one row group per write) also reaches the STOCK path (no KELP kernel, no run config, no forcing file): a
write of 1,100,000 particles (above pyarrow's default row-group size of 1,048,576 rows) gives num_row_groups == 1; the file is
read by read_particlefile (fork env) and its table equals, bit for bit (NaN by pattern), the same data written with stock's
default row grouping (pq.write_table without row_group_size: 2 row groups).

The synthetic set: ds_2d_left's U / V as a stock fieldset, 1,100,000 particles at seeded random positions, a do-nothing
kernel, runtime 1 s, outputdt 2 s: exactly the t = 0 write. The reference is built from the table the fork wrote, so the
comparison covers row grouping only; the values are separately compared with the release arrays.
"""
import numpy as np
import pytest

import _out as O

N = 1_100_000
PYARROW_DEFAULT_ROWS = 1_048_576
SEED = 20261201


@pytest.fixture(scope="module")
def stock_file(tmp_path_factory):
    import parcels
    from parcels._datasets.structured.generic import datasets
    ds = datasets["ds_2d_left"].copy()
    ds = ds[["U_A_grid", "V_A_grid", "grid"]].rename({"U_A_grid": "U", "V_A_grid": "V"})
    fieldset = parcels.FieldSet.from_sgrid_conventions(ds)
    rng = np.random.default_rng(SEED)
    x, y = rng.random(N), rng.random(N)
    pset = parcels.ParticleSet(fieldset, pclass=parcels.Particle, x=x, y=y)

    def DoNothing(particles, fieldset):                    # noqa: N802
        pass

    path = tmp_path_factory.mktemp("g32d") / "stock.parquet"
    pfile = parcels.ParticleFile(str(path), outputdt=np.timedelta64(2, "s"))
    pset.execute(DoNothing, runtime=np.timedelta64(1, "s"), dt=np.timedelta64(1, "s"), output_file=pfile,
                 verbose_progress=False)
    return {"path": path, "x": x, "y": y}


def _bits(a):
    a = np.ascontiguousarray(a)
    if a.dtype.kind == "f":
        return a.view(f"u{a.dtype.itemsize}")
    return a


def test_the_synthetic_set_is_above_the_pyarrow_default_row_group_size():
    assert N > PYARROW_DEFAULT_ROWS


def test_one_write_of_1_100_000_particles_gives_one_row_group(stock_file):
    pf, schema, cols = O.read_pq(stock_file["path"])
    assert pf is not None, "the stock run wrote no file"
    assert pf.metadata.num_rows == N, pf.metadata.num_rows
    assert "kelp_status" not in schema.names, "the stock path must not write the KELP extra columns"
    assert pf.num_row_groups == 1, f"{pf.num_row_groups} row groups for one write (O1: one per write)"


def test_the_file_reads_with_read_particlefile(stock_file):
    from parcels import read_particlefile
    df = read_particlefile(str(stock_file["path"]), decode_times=False)
    assert len(df) == N
    assert {"t", "x", "y", "particle_id"} <= set(df.columns), list(df.columns)
    ids = np.asarray(df["particle_id"])
    assert np.array_equal(np.sort(ids), np.arange(N)), "every particle id exactly once"
    df_dec = read_particlefile(str(stock_file["path"]))
    assert len(df_dec) == N


def test_the_table_equals_the_same_data_written_with_stocks_default_row_grouping(stock_file, tmp_path):
    import pyarrow.parquet as pq
    pf, schema, cols = O.read_pq(stock_file["path"])
    assert pf is not None and pf.num_row_groups == 1, "the fork file must have one row group before the comparison"
    table = pf.read()
    ref_path = tmp_path / "default_grouping.parquet"
    pq.write_table(table, str(ref_path))                   # stock default: row_group_size = 1,048,576 rows
    ref = pq.ParquetFile(str(ref_path))
    assert ref.num_row_groups == 2, f"the reference should have stock's 2 row groups, has {ref.num_row_groups}"
    rtab = ref.read()
    assert rtab.schema.names == table.schema.names
    assert [str(t) for t in rtab.schema.types] == [str(t) for t in table.schema.types]
    assert rtab.num_rows == table.num_rows == N
    for name in table.column_names:
        a, b = table.column(name).to_numpy(), rtab.column(name).to_numpy()
        assert np.array_equal(_bits(a), _bits(b)), f"column {name} differs from the default-grouping copy"


def test_the_values_are_the_release_positions(stock_file):
    _, _, cols = O.read_pq(stock_file["path"])
    assert len(cols.get("particle_id", [])) == N
    order = np.argsort(cols["particle_id"], kind="stable")
    for name in ("x", "y"):
        want = stock_file[name].astype(cols[name].dtype)
        assert np.array_equal(_bits(cols[name][order]), _bits(want)), f"column {name} is not the release array"
    assert np.all(cols["t"] == cols["t"][0]), "one write time"
