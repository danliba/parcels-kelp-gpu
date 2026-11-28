"""Run under orchestra/bin/run-oracle (stock Parcels 4.0.4.dev7). Not a test. MERGE_SPEC v1.39 O10.

    oracle_read.py PATH.parquet OUT.json

Opens the file with the stock tooling and dumps what the G3.2a stock_reader test compares with the fork-env pyarrow read:
parcels.read_particlefile(path) (decode_times True) and read_particlefile(path, decode_times=False): column names, dtype
strings, row count, the first and last t (decoded ISO string / raw value); pyarrow.parquet.read_table: column names, Arrow
types, row count, sha256 of every column's values (numpy bytes). Any exception is dumped as text, not raised.
"""
import hashlib
import json
import sys
import traceback

import numpy as np


def main(path, out):
    res = {"ok": True}
    try:
        import parcels
        import pyarrow.parquet as pq
        res["parcels_version"] = parcels.__version__
        for key, dec in (("decoded", True), ("raw", False)):
            df = parcels.read_particlefile(path, decode_times=dec)
            t = df["t"].to_numpy()
            res[key] = {"columns": list(df.columns), "dtypes": [str(d) for d in df.dtypes], "n_rows": int(df.shape[0]),
                        "t_first": str(t[0]), "t_last": str(t[-1]), "t_unique": [str(v) for v in np.unique(t)]}
        tab = pq.read_table(path)
        res["pyarrow"] = {"columns": tab.column_names, "types": [str(t) for t in tab.schema.types], "n_rows": tab.num_rows,
                          "sha256": {n: hashlib.sha256(np.ascontiguousarray(tab.column(n).to_numpy()).tobytes()).hexdigest()
                                     for n in tab.column_names}}
    except Exception:                                    # noqa: BLE001 (dumped, never raised)
        res["ok"] = False
        res["error"] = traceback.format_exc()
    with open(out, "w") as f:
        json.dump(res, f)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
