# Advanced Topics

Use this surface only for larger refactors, extension points, and API evolution. Small changes use
[Decision Lookup](decision-lookup.md).

---

## Contract

| Field     | Resolution                                                                                                                               |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../../guidelines.md), [Tao source text](../../../system/tao.md), public API registry, ADR/DEC, and SSOT owners. |
| Trigger   | A larger refactor, repeated duplication, extension point, public API transition, or performance trade-off is being evaluated.            |
| Action    | Score the change, choose reuse/extend/extract/new, update durable owners first, and delete parallel surfaces instead of shims.           |
| Evidence  | Refactor metrics, focused tests, policy gates, public API registry/ADR evidence when relevant, and reduced owner/call-path set.          |
| Stop      | No owner reduction, no proof of repeated need, public API drift without registry/ADR, or compatibility shell as default plan.            |

---

## Decision Frameworks

### Trade-off Hierarchy

| Rank | Factor          | Rule                                                                          |
| ---- | --------------- | ----------------------------------------------------------------------------- |
| 1    | Correctness     | Broken behavior or contract drift blocks convenience.                         |
| 2    | Safety          | Prevent data loss, secret exposure, and destructive scope expansion.          |
| 3    | Simplicity      | Fewer semantic owners win when behavior stays explicit.                       |
| 4    | Maintainability | If a future maintainer needs more than 15 minutes to locate the owner, split. |
| 5    | Performance     | Optimize only after profiling evidence crosses the trigger.                   |

### Refactoring Priority

Use `priority = impact * frequency / cost`. Act immediately when priority is above 15, schedule when
it is 10-15, and defer below 10 unless a gate already fails.

### Thresholds

- Impact: cosmetic = 1, local SOLID/DRY fix = 5, architecture or policy owner fix = 10.
- Frequency: rare = 1, repeated per day = 5, repeated per workflow/gate = 10.
- Cost: under 1 hour = 1, same-day = 3, multi-day = 8, multi-week = 13.

---

## Refactoring Strategies

### Four-Phase Methodology

1. Understand: read owner docs, failing gates, import graph, and characterization tests.
1. Define: state the semantic owner, deleted duplicate owners, and evidence gates.
1. Implement: move callers to the owner; do not preserve alias or forwarding shells.
1. Validate: prove lower LOC/CCN or fewer dependency edges, then run scoped gates.

### Rule of Three

First occurrence stays concrete. Second occurrence is tolerated with notes only when it does not add
a second owner. Third occurrence must extract to the semantic owner.

### Risk

- Low: local code/config, narrow tests.
- Medium: package boundary or command behavior, integration tests plus policy gates.
- High: public API, architecture, security, data migration, or provider integration; update
  ADR/DEC/SSOT before code.

### Refactoring Metrics

- Distinct first-party imports per module: \<= 3 target.
- First-party import chain depth: \<= 4.
- Circular dependencies: 0.
- CCN per touched function: \<= 10.
- Net result for a convergence refactor: fewer owners, fewer call paths, or fewer gates with the
  same behavioral coverage.

---

## API Evolution

### Active Repo Rule

Do not add deprecation wrappers, alias shells, or side-by-side forwarding APIs as the default
evolution mechanism. Move callers to the canonical owner in the same change.

### Public API Changes

- If the API is externally supported, update the public API registry and governing ADR/DEC before
  implementation.
- A transition surface is allowed only when the registry/ADR declares it, names its owner, names its
  removal gate, and includes tests that fail after the removal window.
- Internal package APIs do not get compatibility shells; update imports directly.

### Versioning

- MAJOR: breaking public API changes.
- MINOR: new supported public capabilities.
- PATCH: compatible fixes with no new public surface.
