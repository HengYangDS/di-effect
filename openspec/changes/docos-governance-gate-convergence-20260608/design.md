# Design: docos-governance-gate-convergence-20260608

## Decision

Treat relation-integrity as a registry governance gate and call the existing CLI from existing gate
surfaces:

- `di-effect docs check fast` runs it between registry sync and DocOS artifact checks.
- `di-effect policy run` receives it through the docs policy catalog.
- pre-commit runs it when registry relation truth or the relation-integrity runtime changes.

## Rationale

Relation metadata is registry-owned. The check should therefore remain a validator over
`docs/_meta/registry.toml`, not a generator side effect and not a second facts format. The fast docs
path already has a global DocOS preflight for docs changes, so adding one lightweight CLI step there
keeps local feedback immediate without widening markdown-only checks.

## Boundaries

- The gate does not mutate registry records or generated artifacts.
- The gate does not accept markdown target files; relation truth is global by subject.
- Generated quality inventory remains a projection and is refreshed only if policy catalog output
  changes.

## Alternatives Rejected

- Only documenting the manual command: rejected because cleanup safety must be enforceable by
  routine gates.
- Embedding relation validation in artifact control: rejected because artifact control remains a
  projection freshness check.
- Adding target-scoped relation checks: rejected because canonical subject ownership and
  supersession symmetry are global invariants.
