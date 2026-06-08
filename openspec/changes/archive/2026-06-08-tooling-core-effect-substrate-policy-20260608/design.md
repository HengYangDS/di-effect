# Design: Tooling Core Effect Substrate Policy Registration

---

## Context

The tooling core-authority check discovers runtime-heavy lanes under configured authority roots and
requires each discovered lane to be declared in `.config/tooling/repo/tooling_core_authority.toml`.
`effect_substrate` was added under `repo/policy/runtime`, so it is discovered as a child lane.

---

## Decision

Declare `effect_substrate` as a `converged` lane with required core families matching its direct
imports:

- `computation` through core `Effect` and `Result`.
- `planning` through core policy and diagnostic types.
- `extension` through core event envelope and event bus contracts.

This keeps the policy strict while recognizing the substrate as an explicit core-backed lane.

---

## Alternatives Rejected

- Marking the lane as `migration_inventory`: rejected because the lane already exists to consume
  core primitives directly.
- Excluding the lane from discovery: rejected because that would weaken governance for new
  runtime-heavy policy lanes.
