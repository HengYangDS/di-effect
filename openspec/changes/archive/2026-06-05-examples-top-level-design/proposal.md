# Proposal: examples-top-level-design

---

## Why

The current `examples/` tree mixes stable capability subjects with learning stages, production
posture, solution packaging, and runtime artifact state. That violates the repo layout rule to group
by durable domain subject rather than phase, audience, or workflow, and it also let a tracked
`examples/var/` artifact appear as if runtime output were authored example truth.

The redesign must reduce owners, not rename them. `data_platform` must be the only owner for
data-platform examples; hot-path blueprints, governance, observability, streaming, orchestration,
feature-store, ingestion, CDC/PIT, fusion, and quant examples are leaves under that owner. Core
contracts and pipeline DSL examples are separate stable capability subjects. Runtime output remains
under root `var/` and is not mirrored under `examples/`.

---

## What Changes

In scope:

- Replace flat example families with stable public roots: `core/`, `pipeline_dsl/`, and
  `data_platform/`.
- Keep private helper code under owner-local runtime packages: `examples/_runtime/` for shared
  example console/io helpers and `examples/data_platform/_runtime/` for data-platform helper code.
- Fold the former data-platform solution blueprint into `examples/data_platform/hot_path/`.
- Split former production-stage examples into semantic data-platform leaves:
  `governance/`, `observability/`, `streaming/`, and `feature_store/`.
- Delete the tracked `examples/var/...` runtime artifact and remove the format-policy allowance that
  made that path look supported.
- Update example commands, imports, tests, docs, and projection loaders to use canonical modules
  directly.

Out of scope:

- Changing data-platform runtime semantics, PIT behavior, orchestration adapter semantics, or
  current
  provider support claims.
- Introducing compatibility modules for old example paths.
- Moving non-example resource-pack internals that intentionally keep their own resource IDs.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-top-level-ontology; reuse=extend; change=examples
  publish semantic capability roots, reject role/posture roots such as learning, solutions,
  fixtures, or production, and forbid tracked runtime state beneath `examples/`;
  facet:lifecycle=implementation,validation; facet:surface=docs,schema;
  facet:consumer=human,agent; facet:authority=repo-local
- `data-platform`: subject=data-platform-example-topology; reuse=extend; change=data-platform
  examples converge under one `examples/data_platform/` owner with semantic leaves and updated
  external profile fixture paths, without changing current-LTS support claims;
  facet:lifecycle=implementation,validation; facet:surface=docs,cli;
  facet:consumer=human,agent; facet:support_status=current-lts; facet:authority=repo-local

---

## Impact

- Affected examples:

  - `examples/core/**`
  - `examples/pipeline_dsl/**`
  - `examples/data_platform/**`
  - `examples/_runtime/**`

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/examples.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery/control.py`
  - Orchestration projection loaders that import example modules.
  - Example integration/unit tests that import moved modules.

- Affected docs/specs:

  - `examples/README.md`
  - `examples/index.md`
  - `examples/reference.md`
  - Data-platform guides that link to canonical examples.
  - Format-selection guidance that previously allowed `examples/var/artifacts/`.
  - `openspec/specs/repo-ontology-governance/spec.md`
  - `openspec/specs/data-platform/spec.md`

- Interfaces, migrations, or operational risks:

  - Old `examples.<flat_family>` import paths are intentionally removed.
  - Dotted module examples passed to workflow commands must use new canonical modules.
  - No compatibility wrapper modules are added for old paths.
