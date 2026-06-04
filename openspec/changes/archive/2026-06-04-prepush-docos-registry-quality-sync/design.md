# Design: Pre-Push DocOS Registry Quality Sync

---

## Decision

Use the existing generated-artifact commands as the only writers for this batch:

- `di-effect docs sync registry`
- `di-effect docs artifacts control`
- `di-effect docs toctree`
- `di-effect repo quality-inventory generate`
- `di-effect docs normalize markdown reference-breaks`

The resulting tracked files are accepted as projections of their existing source registries and
command catalog inputs.

## Rationale

The failure happened at the composed publication boundary. Earlier task-scoped checks proved their
own changed surfaces, but the pre-push full policy evaluated the accumulated local `dev` candidate
after multiple task closeouts and parallel commits. That boundary can expose generated projections
that are stale only in the combined branch state.

The fix is therefore not a new checker. The existing full policy already detected the projection
drift and docs fast detected the reference-break residue. This batch synchronizes the derived
projections, keeps the reference key semantic after normalization, and records the closure in the
capability specs.

## Validation

- Run DocOS registry, catalog, and toctree checks after generation.
- Run quality tooling inventory generation and coverage checks after generation.
- Run docs fast checks for changed Markdown surfaces.
- Run reference-label checks for the normalized OpenSpec specs README.
- Run OpenSpec validation and spec-delta checks.
- Run skill scan/proof and fast-cached policy in changed-tree scope.
- Archive the change and rerun post-archive gates before commit.
