# Data Ingestion Examples

`ingestion/` owns data-platform examples for source connectors and storage entrypoints. Public
modules in this leaf are payload runners: `main()` returns `dict[str, object]`.

## Public Areas

| Area          | Files                                                                 |
| ------------- | --------------------------------------------------------------------- |
| `connectors/` | `database.py`, `dataframe.py`, `dolphindb.py`, `rdbms.py`, `redis.py` |
| `storage/`    | `hybrid.py`, `memmap.py`, `object_store.py`                           |

Private `_...` directories hold implementation support for those public modules.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.ingestion.connectors.database
di-effect repo workflow examples --example examples.data_platform.ingestion.connectors.rdbms
di-effect repo workflow examples --example examples.data_platform.ingestion.storage.hybrid
```

## Related Subjects

- [`../cdc_pit/`](../cdc_pit/): examples that consume source change events.
- [`../fusion/`](../fusion/): examples that combine data from multiple sources.
