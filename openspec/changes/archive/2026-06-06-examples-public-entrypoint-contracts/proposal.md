# Proposal: examples-public-entrypoint-contracts-20260606

## Why

The examples catalog now separates data-platform payload runners, exit-code runners, opt-in e2e
runners, and spec sources. The same discipline is still missing for core and pipeline DSL examples:
several public entrypoints declare `main() -> object` even though they are process smoke runners
that return an exit code.

That weak annotation lets public examples drift away from the repository's current proof posture.
The catalog should say which public examples return payloads, which return exit codes, and which are
spec sources, and tests should fail when a public entrypoint hides that contract behind `object`.

---

## What Changes

In scope:

- Classify cataloged public examples into payload runners, exit-code runners, and spec sources.
- Tighten core and pipeline DSL wrapper entrypoints that still declare `main() -> object`.
- Fix `result_basics.py` so its public runner returns an explicit process exit code.
- Add regression coverage that checks public `main()` annotations against catalog proof kinds.
- Update examples planning/reference docs to describe the broader public proof-kind contract.

Out of scope:

- Moving examples into a different topology.
- Promoting private `_...` implementation modules into public example families.
- Changing data-platform e2e opt-in behavior or provider/backend support claims.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-public-entrypoint-contracts; reuse=extend;
  change=cataloged public examples distinguish payload runners, exit-code runners, and spec sources
  across all top-level example subjects, and public `main()` annotations must match that
  classification; facet:lifecycle=implementation,validation; facet:surface=docs,schema;
  facet:authority=repo-local; facet:support_status=current-lts; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `examples/core/advanced/factory.py`
  - `examples/core/dependency_injection/injector_providers.py`
  - `examples/core/results/result_basics.py`
  - `examples/pipeline_dsl/pipeline_steps.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_catalog.py`
  - `tests/integration/examples/test_examples_index.py`
  - `examples/catalog-governance.md`
  - `examples/reference.md`

- Interfaces, migrations, or operational risks:

  - Public example modules keep their existing module names and command invocations.
  - The change tightens annotations and test expectations only; it does not add runtime backends.
