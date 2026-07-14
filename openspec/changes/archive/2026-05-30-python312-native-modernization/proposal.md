# Proposal: Python 3.12 Native Modernization

---

## Why

The repository runtime floor is Python 3.12 and the supported runtime window is `>=3.12,<3.15`, but
the default lint contract still left pyupgrade modernization outside the normal Ruff lane and active
code still carried runtime floor annotation forms.

That mismatch lets obsolete syntax re-enter the active codebase even after the epoch switch. The fix
belongs in the quality gate and source shape, not in another guidance document.

---

## What Changes

In scope:

- Make Ruff `UP` modernization part of the default Python quality contract.
- Remove retired `UP006`, `UP007`, and `UP035` exclusions from the default config.
- Convert active Python sources from legacy `typing` generics, `Optional`/`Union` annotations, and
  type comments to Python 3.12-native syntax.
- Use `from __future__ import annotations` where forward references need postponed annotation
  evaluation.

Out of scope:

- Replacing Typer with Cyclopts.
- Replacing attrs value objects with dataclasses or Pydantic models.
- Changing public CLI semantics or runtime behavior.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=python312-native-modernization; reuse=extend; change=the default Python
  quality lane enforces pyupgrade modernization and active code uses Python 3.12-native annotation
  syntax instead of retired compatibility-era forms; facet:surface=cli,schema;
  facet:lifecycle=validation

---

## Impact

- Affected code:

  - `.githooks/**/*.py`
  - `packages/**/*.py`
  - selected test support modules touched by active annotations

- Affected config:

  - `pyproject.toml`

- Affected spec:

  - `openspec/specs/proof-baseline/spec.md`

- Operational risk:

  - This is intentionally destructive at the syntax layer. The proof boundary is unchanged runtime
    behavior under Python 3.12 plus the existing 3.12/3.13/3.14 CI matrix.
