# di-effect-dataeng

Data engineering helpers for di-effect.

---

## Modules

- `di_effect_dataeng.assets`
- `di_effect_dataeng.binlog`
- `di_effect_dataeng.checks`
- `di_effect_dataeng.cost`
- `di_effect_dataeng.csv_io`
- `di_effect_dataeng.dataframes`
- `di_effect_dataeng.io_connectors`
- `di_effect_dataeng.quality`
- `di_effect_dataeng.schema_checkpoint`
- `di_effect_dataeng.transforms`

---

## Usage

```python
import di_effect_dataeng.csv_io
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `great_expectations`
- `pandas`
- `soda` (Python >=3.9,\<3.12)
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
