# Proposal: Framework Selection Retirement

---

## Why

The repository has active Python 3.12+ dependency facts, optional requirement lanes, framework
membrane contracts, and config-format policy, but the selection posture is spread across ADRs,
OpenSpec deltas, pyproject metadata, and generated guides. That leaves room for stale pre-floor Python-era
residue, framework shopping lists, and requirements-file split authority.

This change creates one compact framework and dependency retirement matrix that answers the
recurring questions around Pydantic, Pydantic Settings, attrs, dataclasses, configuration formats,
Great Expectations, Soda, Pandera, requirements files, uv, pixi, and Python 3.12+.

---

## What Changes

In scope:

- Add BP-037 as the framework dependency retirement and selection blueprint.
- Register BP-037 in the active blueprint authority chain.
- Add a provider-boundaries requirement that framework and dependency selection must use the
  retirement matrix, role membranes, and projection authority rules.

Out of scope:

- No dependency promotion or removal.
- No bulk requirements regeneration.
- No runtime config-framework migration.
- No quality-engine adapter implementation.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `provider-boundaries`: subject=framework-selection-retirement; reuse=extend; change=add dependency
  and framework retirement matrix with provider membrane and projection authority rules;
  facet:lifecycle=authoring,validation; facet:surface=docs,schema; facet:authority=repo-local;
  facet:consumer=agent,human,hybrid

---

## Impact

- Affected docs:

  ```text
  docs/operations/blueprint/README.md
  docs/operations/blueprint/bp-037-framework-dependency-retirement-selection.md
  ```

- Affected specs:

  ```text
  openspec/specs/provider-boundaries/spec.md
  ```

- Operational risk:

  - Low. This is a docs/spec authority change only.
  - It narrows support claims and does not activate or remove dependencies.
