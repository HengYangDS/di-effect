# Examples Catalog Governance

This document records the durable maintenance contract for the `examples/` subject. It keeps catalog
rules close to the owner surface without turning follow-up planning into another example hierarchy.

## Authority

| Concern                  | Owner                                      |
| ------------------------ | ------------------------------------------ |
| Executable inventory     | [`example_catalog.py`](example_catalog.py) |
| Documentation projection | [`example_docs.py`](example_docs.py)       |
| Public lookup            | [`index.md`](index.md)                     |
| Contributor rules        | [`CONTRIBUTING.md`](CONTRIBUTING.md)       |
| Support commands         | [`reference.md`](reference.md)             |

`examples/` has one physical owner surface. Public path, proof kind, workflow lane, default sweep,
e2e, notebook reference, and support-boundary facts belong in the executable catalog. Human docs may
project or explain those facts, but they must not become a second hand-written inventory.

---

## Maintenance Rules

### Public Python Examples

- Add or move a public Python example by updating `EXAMPLE_CATALOG` first.
- Keep payload, exit-code, spec-source, default-sweep, data-platform workflow, and opt-in e2e facts
  derived from catalog entries.
- Keep public module docstrings shaped around responsibility, usage, and boundary.
- Keep public runners deterministic: payload examples return `dict[str, object]`, exit-code examples
  return `int`, and spec-source examples do not expose `main()`.
- Keep private `_...` implementation modules out of public navigation tables.

### Data-Platform Examples

- Keep `data_platform/` as the single data-platform owner; do not create `solutions/`, `learning/`,
  `fixtures/`, `production/`, `_support/`, or `var/` roots under `examples/`.
- Keep leaf READMEs narrative only. They may explain the leaf boundary, but public entrypoint facts
  stay in `EXAMPLE_CATALOG`.
- Promote repeated helper behavior into `examples/data_platform/_runtime/` only when multiple leaves
  need the same implementation detail.
- Keep provider execution, provider persistence, mutation, rollback, target engines, target
  schedulers, metadata portals, lineage systems, and model registries outside current support claims
  until a tracked adapter proof promotes them.

### Notebooks

- Keep notebooks as interactive references, not workflow proof gates.
- Add or move a cataloged notebook by updating `NOTEBOOK_CATALOG` first.
- Keep notebook files output-free, execution-count-free, and backed by a cataloged executable
  authority example.
- Keep notebook code cells parseable as static Python and free of frontend-only magic or shell
  command prefixes.

### Documentation Projections

- `examples/index.md` owns lookup placement, not catalog fact authorship.
- `examples/README.md` owns top-level boundary and proof-summary narrative, not public entrypoint
  inventory.
- Generated blocks are rendered by `examples/example_docs.py`; refresh them after catalog changes
  (the index tests compare each block with the renderer).
- If generated blocks disagree with catalog entries, fix the catalog owner or projection renderer
  first, then refresh the docs.

---

## Proof Closure

Use these commands as the closeout surface for examples work:

```bash
python -m pytest tests/unit/examples tests/integration/examples
```

`python -m examples.data_platform.quant.daily_factor_pipeline` is an opt-in integration proof. It
requires the optional e2e dependency set and local services declared by the quant daily pipeline.
