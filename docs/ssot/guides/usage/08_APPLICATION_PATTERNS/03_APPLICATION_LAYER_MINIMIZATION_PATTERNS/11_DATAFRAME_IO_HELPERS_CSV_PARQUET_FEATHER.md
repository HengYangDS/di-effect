# 11.11 Dataframe IO Helpers - CSV/Parquet/Feather

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-DF-IO-001`

- **Document references**: guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md

```python
import pandas as pd
import polars as pl

from di_effect_dataframe.io import read_csv, write_csv
from di_effect_dataframe.io import read_parquet, write_parquet
from di_effect_dataframe.io import read_feather, write_feather

df = read_csv("data.csv", pandas_module=pd)
write_csv(df, "snapshot.csv", index=False)

pl_df = read_parquet("data.parquet", polars_module=pl)
write_parquet(pl_df, "snapshot.parquet", compression="zstd")

arrow_tbl = read_feather("data.feather")  # falls back to pyarrow if installed
write_feather(arrow_tbl, "snapshot.feather")
```
