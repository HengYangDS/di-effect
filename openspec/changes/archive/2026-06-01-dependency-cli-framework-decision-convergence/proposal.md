# Change: Dependency And CLI Framework Decision Convergence

---

## Why

Pydantic optionality and Cyclopts migration are both repo-governance decisions that must not remain
as free-text intent. Cyclopts already has structured migration proof gates and an active bounded
pilot. Pydantic optionality has owner, extra, validator, and lock-family checks, but the promotion
condition from optional to mandatory is still represented mainly as prose fragments.

That leaves a rollback path: a future edit can preserve the words "import-baseline proof" or
"benchmark" while removing the actual command-plane proof relation.

## What Changes

- Add structured Pydantic promotion proof gates to
  `.config/tooling/repo/optional_dependencies.toml`.
- Parse those gates in the optional dependency policy helper.
- Validate expected gate ids, coverage tokens, command-plane tool ids, and evidence scopes before
  the optional dependency boundary can pass.
- Keep Cyclopts as a bounded pilot and do not widen global replacement scope in this change.
- Update runtime-readiness OpenSpec with the structured Pydantic promotion-gate requirement.

## Non-Goals

- No global Typer-to-Cyclopts migration.
- No promotion of Pydantic into mandatory runtime dependencies.
- No new dependency authority file.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=pydantic-promotion-proof-gates; reuse=extend; change=optional
  Pydantic can only be promoted to a mandatory runtime dependency after structured promotion gates
  bind core invariant, import-baseline, dependency-impact, and benchmark evidence to registered
  command-plane tools; facet:surface=schema; facet:lifecycle=validation

## Impact

- Affected policy:

  - `.config/tooling/repo/optional_dependencies.toml`

- Affected checker:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/optional_dependencies.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/optional_dependency/pydantic_promotion_gates.py
    ```

- Affected tests:

  - `tests/unit/di_effect_tooling/repo/test_optional_dependencies_policy.py`

## Proof

- Focused optional dependency policy tests.
- CI runtime policy composition test.
- Optional dependency usage and extras checks.
- OpenSpec validation and archive proof.
