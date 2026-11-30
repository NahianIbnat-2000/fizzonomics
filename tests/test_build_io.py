"""The build must not rewrite a data file whose content is unchanged (its hash is the release's data snapshot)."""
import hashlib
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
from fizz.build import write_parquet  # noqa: E402


def test_unchanged_data_keeps_file_bytes(tmp_path):
    f = tmp_path / "x.parquet"
    df = pd.DataFrame({"period": pd.date_range("2020-01-01", periods=3, freq="MS"), "v": [1.0, 2.0, None]})
    assert write_parquet(df, f)
    before = hashlib.sha256(f.read_bytes()).hexdigest()
    assert not write_parquet(df.copy(), f)
    assert hashlib.sha256(f.read_bytes()).hexdigest() == before
    df.loc[2, "v"] = 3.0
    assert write_parquet(df, f)
