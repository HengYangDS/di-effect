# di-effect-dataframe

Dataframe helpers for di-effect.

Focus:
- Pandas/Polars dataframe creation
- Arrow table helpers for zero-copy workflows
- CSV/Parquet/Feather IO via pandas/polars/pyarrow

Public API notes:
- `di_effect_dataframe.frames.create_polars_frame` builds a Polars DataFrame.
- `di_effect_dataframe.frames.polars_to_arrow` exports to Arrow.
- `di_effect_dataframe.frames.arrow_to_polars` converts Arrow tables to Polars.
- `di_effect_dataframe.frames.create_arrow_table` builds Arrow tables from mappings.
- `di_effect_dataframe.io.create_pandas_frame` builds a pandas DataFrame.
- `di_effect_dataframe.io.read_csv`/`write_csv` handle CSV with pandas or polars.
- `di_effect_dataframe.io.read_parquet`/`write_parquet` handle parquet with pandas/polars/pyarrow.
- `di_effect_dataframe.io.read_feather`/`write_feather` handle feather/IPC with pandas/polars/pyarrow.

Optional dependencies:
- pandas
- polars
- pyarrow
