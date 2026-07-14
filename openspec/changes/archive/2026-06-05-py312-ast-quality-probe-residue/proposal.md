# Proposal: py312-ast-quality-probe-residue

---

## Why

The repository runtime floor is Python 3.12, but active AST helper code and tests still preserved
legacy parser-node compatibility for `Str`, `NameConstant`, and `Index` shapes that are no longer
part of the active parser contract. Keeping those compatibility paths makes policy tooling harder
for agents to reason about and keeps pre-floor Python/3.7-era semantics alive in executable helpers.

Active data-platform guidance also mixed optional data-quality backends with production quality
authority. Great Expectations, Soda, and Pandera may remain optional resolver and smoke probes, but
quality meaning must stay owned by repo IR, registries, and contracts until a backend is promoted by
a concrete adapter contract.

---

## What Changes

In scope:

- Remove legacy AST literal/index support from active Python AST helper surfaces.
- Update focused tests to assert Python 3.12 `ast.Constant` and direct subscript slice behavior.
- Reword data-quality guidance so GX/Soda/Pandera are optional probes rather than production quality
  authorities.
- Refresh generated documentation catalog metadata after doc size changes.

Out of scope:

- Removing optional extras or runtime probe functions for Great Expectations, Soda, or Pandera.
- Rewriting archived OpenSpec history that records earlier Python compatibility decisions.
- Changing the active Python runtime floor or optional dependency profile structure.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=python-ast-helpers; reuse=extend; change=active Python policy helpers
  use Python 3.12 parser shapes only; facet:surface=schema; facet:consumer=agent
- `data-platform`: subject=data-quality-probes; reuse=extend; change=external data-quality engines
  are optional probes unless promoted by an owned contract; facet:surface=docs; facet:consumer=human

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.python_ast.resolution.literals`
  - `di_effect_tooling.repo.python_ast.patterns`
  - Python AST and portability inspection tests

- Affected docs:

  - requirements README
  - data-platform guides
  - terminal architecture blueprint

- Validation:

  - focused Python AST and portability tests
  - `ruff check` on touched Python files
  - DocOS catalog check
  - OpenSpec validation
