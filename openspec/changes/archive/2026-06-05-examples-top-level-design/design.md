# Design: examples-top-level-design

---

## Context

The old `examples/` tree used mixed axes:

- `foundations/` and `dsl_and_pipelines/` were capability examples.
- `data_ingestion/`, `cdc_and_pit/`, `quant_scenarios/`, and `data_fusion/` were data-platform
  domain leaves promoted to top-level roots.
- `advanced_production/` was a lifecycle posture, not an owner.
- `solutions/data_platform/` duplicated the data-platform owner.
- `examples/var/` stored runtime output beneath examples.

Tao and taxonomy governance require one subject, one owner, and compaction before new owner
surfaces. The redesign therefore must remove axes that describe audience, stage, format, or artifact
kind when those axes do not own the governed subject.

---

## Decisions

1. Use stable public roots under `examples/`:

   - `core/`: DI, Result, Effect, Computation, and advanced core-contract examples.
   - `pipeline_dsl/`: Pipeline DSL, spec/plan/runner, and pipeline notebook examples.
   - `data_platform/`: all data-platform examples and data-platform-only internal runtime helpers.

2. Keep non-owner support private and local:

   - `examples/_runtime/` owns cross-example runtime helpers.
   - `examples/data_platform/_runtime/` owns data-platform example helper code.
   - No top-level `_support/` root is introduced.

3. Keep notebooks under the capability they teach:

   - Core notebooks live under `examples/core/notebooks/`.
   - Pipeline notebooks live under `examples/pipeline_dsl/notebooks/`.
   - `notebooks/` is not a top-level owner.

4. Keep data-platform single-owned:

   - `solutions/data_platform` is folded into `data_platform/hot_path`.
   - Former production-stage material is split into semantic leaves:
     `observability`, `governance`, `streaming`, and `feature_store`.
   - Existing domain leaves stay under `data_platform`: `ingestion`, `cdc_pit`, `fusion`,
     `quant`, and `orchestration`.

5. Delete tracked runtime artifacts beneath `examples/`:

   - `examples/var/artifacts/e2e/data_map_hot_path_health/data_map_snapshot.json` is removed.
   - Runtime output remains generated under root `var/artifacts/...`.
   - Format-selection policy no longer allowlists `examples/var/artifacts/`.

6. Update callers directly:

   - Import paths, tests, docs, pipeline specs, and workflow projections target the new canonical
     modules.
   - No forwarding modules, re-export shells, or alias compatibility surfaces are added.

---

## Topology

```text
examples/
├── _runtime/
├── core/
│   ├── advanced/
│   ├── dependency_injection/
│   ├── effects/
│   ├── notebooks/
│   └── results/
├── data_platform/
│   ├── _runtime/
│   ├── cdc_pit/
│   ├── feature_store/
│   ├── fusion/
│   ├── governance/
│   ├── hot_path/
│   ├── ingestion/
│   ├── observability/
│   ├── orchestration/
│   ├── quant/
│   └── streaming/
└── pipeline_dsl/
    └── notebooks/
```

---

## Validation

- `di-effect repo openspec official validate --changes`
- `di-effect repo openspec check change-completeness`
- Focused example and data-platform tests.
- Focused format-selection and pipeline-spec tests.
- Ruff/import checks over touched Python surfaces when the functional tests pass.
