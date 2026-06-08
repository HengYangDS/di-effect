---
id: ADR-032-python-portability-boundary
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 2.2
decision_changed: 2026-05-22
record_reviewed: 2026-05-22
summary: Python Runtime Boundary
supersedes:
superseded_by:
links:
---

# ADR-032: Python Runtime Boundary

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 2.2
- **Decision Change Date**: 2026-05-22
- **Record Review Date**: 2026-05-22
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Global / Python
  runtime boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

## Constraints

- Python 3.12+ is the active runtime floor; use available stdlib APIs directly.
- Do not add compatibility packages, forwarding modules, alias shells, or caller-preservation
  wrappers for removed runtime surfaces.
- Packages declare direct third-party dependencies they import; direct `attrs` imports require a
  package-local `attrs` dependency.
- Runtime primitives that remain useful must have concrete owners such as
  `di_effect_core.runtime.maps.backend`, `di_effect_core.typing.dynamic`, or
  `di_effect_core.runtime.sdk.boundary`.
- Active source, package metadata, README examples, and public import contracts must not contain
  `di_effect_foundation`.

## Decision

Python 3.12 is the runtime floor. The repository imports Python 3.12 stdlib APIs directly and does
not maintain a local compatibility package for stdlib, `attrs`, or importlib behavior.

The historical `di-effect-foundation` package and the `di_effect_foundation` namespace are retired.
They MUST NOT appear in active package sources, package metadata, README examples, or public import
contracts.

## Runtime Ownership

| Concern                  | Canonical owner                                      |
| ------------------------ | ---------------------------------------------------- |
| Value objects            | Direct `attrs` imports with package-local dependency |
| Cache helpers            | `functools`                                          |
| Context managers         | `contextlib`                                         |
| Date/time ISO parsing    | `datetime.date` and `datetime.datetime`              |
| Import metadata          | `importlib.metadata`                                 |
| Import resources         | `importlib.resources`                                |
| Path helpers             | `pathlib`                                            |
| Shell joining            | `shlex`                                              |
| TOML parsing             | `tomllib` inside the canonical TOML loader           |
| Time zones               | `zoneinfo`                                           |
| Persistent map selection | `di_effect_core.runtime.maps.backend`                |
| Dynamic typing helpers   | `di_effect_core.typing.dynamic`                      |
| SDK boundary helpers     | `di_effect_core.runtime.sdk.boundary`                |

## Dependency Policy

Packages declare the third-party dependencies they import. `attrs` is a direct dependency of each
package that imports it. `di-effect-core` owns `pyrsistent` and the optional `immutables` extra for
map backend acceleration.

## Governance

The portability proof gates now enforce retired-namespace absence rather than wrapper usage. They
fail any active `di_effect_foundation` import or source directory and direct maintainers to stdlib,
direct dependencies, or concrete `di_effect_*` modules.

## Consequences

- No caller-preservation shell is provided for `di_effect_foundation`.
- Wrapper tests for removed stdlib helpers are deleted.
- Active documentation and examples name direct stdlib APIs, direct `attrs`, or core runtime
  modules.
- Historical release notes and archived OpenSpec changes may still describe the retired package as
  historical evidence, but active guidance must not route new work through it.

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                            | Impact                                                           | Evidence                                                                        |
| ------- | ---------- | ------------ | ------------------------------------------ | ---------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| 2.2     | 2026-05-22 | Clarified    | Record foundation boundary ledger history  | Narrows interpretation without expanding the decision authority. | [Decision Change Ledger](#decision-change-ledger) + [Constraints](#constraints) |
| 2.1     | 2026-05-22 | Amended      | Remove foundation runtime boundary package | Changes active ruling while preserving the decision identity.    | [Decision](#decision) + [Runtime Ownership](#runtime-ownership)                 |
| 2.0     | 2026-05-22 | Amended      | Update Python runtime foundation boundary  | Changes active ruling while preserving the decision identity.    | [Runtime Ownership](#runtime-ownership) + [Governance](#governance)             |
