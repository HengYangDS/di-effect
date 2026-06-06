# Proposal: Repo Ontology Clock Boundary

---

## Why

Repo ontology generation builds derived RepoOS JSON and Markdown artifacts, but the payload builder
still obtains `generated_at_utc` through a stdlib wall-clock helper. That lets projection code own
runtime time locally instead of receiving it from the core `Clock` boundary.

This change keeps ontology loading, view compilation, rendering, and artifact comparison as
projection logic. Runtime time acquisition moves to the CLI boundary, and the payload builder
receives the generated timestamp explicitly.

## What Changes

In scope:

- Make `build_repo_ontology_payload()` require explicit `generated_at_utc`.
- Bind `di_effect_tooling.repo.repo_ontology.cli.generate._run()` to the core `Clock` boundary when
  constructing RepoOS ontology payload timestamps.
- Preserve canonical `Z` timestamp rendering through the shared UTC formatter.
- Add deterministic unit coverage proving the CLI passes an injected clock timestamp into the
  payload builder.

Out of scope:

- No change to ontology loading, view compilation, Markdown rendering, artifact comparison, or
  rules-root projection.
- No new repo ontology runtime manager, event publisher, or timestamp helper layer.
- No broad migration of unrelated compliance, Chronicle, telemetry, lock, or duration timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=repo-ontology-clock-boundary; reuse=extend; change=make RepoOS
  ontology generation supply generated time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology/cli/generate.py
  packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology/generation.py
  tests/unit/di_effect_tooling/repo_ontology/cli/test_generate.py
  tests/unit/di_effect_tooling/repo_ontology/test_generation.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - `_run()` gains a keyword-only `clock` injection point for deterministic tests.
  - `build_repo_ontology_payload()` gains an explicit `generated_at_utc` input.
  - Normal command execution uses the existing core `system_clock()` bridge.
