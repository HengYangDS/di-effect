# di-effect-data

Pipeline DSL, canonical data contracts, runtime IO, and dataframe/lakehouse helpers for di-effect.

---

## Semantic Planes

- `artifacts/`: `contracts/`, `descriptors/`, `snapshots/`
- `runtime/`: `execution/`, `planning/`, `governance/`, `distribution/`
- `io/`: `tabular/`, `storage/`, `runtime/`, `streaming/`, `connectors/`,
  `connectors/registration/`, `spec/`
- `io/spec/`: `database/`, `filesystem/`, `storage/`, `cache/`, `network/`
- `io/connectors/registration/`: `database/`, `filesystem/`, `storage/`, `cache/`, `network/`
- `ir/`: `query`, `translation/`, `storage/`, `execution/`
- `quality/`: `contracts/`, `catalog/`, `runtime/`
- `checkpoints/`: `stores`, `schema`
- `cdc/`: `events`, `checkpoint`, `metrics`, `zipper`, `binlog`, `fusion`
- `metadata/`: `keys`, `validation`, `registry/`, `policy/`
- retained roots and families: `pipeline/`, `policy/`, `transforms/`, `memmap/`

`di_effect_data.artifacts.snapshots.data_map` owns snapshot build, index/filter, diff, and lineage
traversal helpers for dataset maps, while `di_effect_data.io.*` owns ingress/egress mechanics and
`di_effect_data.runtime.*` owns execution posture.

`di_effect_data.pipeline.spec.PipelineSpec` is the canonical source for derived graph projections.
`PipelineSpec.graph_projection()` owns the deterministic `order`, `edges`, and `roots` view consumed
by orchestration export, pipeline IR, data-map snapshots, and data API derivations rather than
re-deriving them from caller declaration order.

---

## Usage

```python
import di_effect_data.io.connectors.registration.database.rdbms.register
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

Optional extras expose adapter capability only. Data-quality and compute packages such as
`great_expectations`, `dask`, and `ray` remain compatibility lanes until a concrete adapter
contract, ownership boundary, and policy proof admits a specific framework into production
semantics.

- `api` (installs `di-effect-adapters[httpx]`)
- `croniter`
- `delta`
- `dask`
- `dbt`
- `great_expectations`
- `kafka` (installs `di-effect-adapters[kafka]`)
- `memmap`
- `pandas`
- `polars`
- `pyarrow`
- `ray`
- `sftp` (installs `di-effect-adapters[sftp]`)
- `all` (every extra of the package)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [CHANGELOG.md](../../CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][guide-quick-reference]

[guide-quick-reference]: ../../docs/guides/reference/quick-reference.md
