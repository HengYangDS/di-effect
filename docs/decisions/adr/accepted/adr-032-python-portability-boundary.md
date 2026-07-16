---
id: ADR-032-python-portability-boundary
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 2.3
decision_changed: 2026-07-14
record_reviewed: 2026-07-14
summary: 'Python Runtime Boundary'
supersedes:
superseded_by:
links:
---

# ADR-032: Python Runtime Boundary

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 2.3
- **Decision Change Date**: 2026-07-14
- **Record Review Date**: 2026-07-14
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Global / Python
  runtime boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

## Constraints

- Python 3.12+ is the active runtime floor; use available stdlib APIs directly.
- Do not add forwarding packages, forwarding modules, alias shells, or caller-preservation wrappers
  for removed runtime surfaces.
- Packages declare direct third-party dependencies they import; direct `attrs` imports require a
  package-local `attrs` dependency.
- Runtime primitives that remain useful must have concrete owners such as
  `di_effect_core.runtime.maps.backend`, `di_effect_core.typing.dynamic`, or
  `di_effect_core.runtime.sdk.boundary`.
- Active source, package metadata, README examples, and public import contracts must not contain
  removed compatibility namespaces.

## Decision

Python 3.12 is the runtime floor. The repository imports Python 3.12 stdlib APIs directly and does
not maintain local forwarding packages for stdlib, `attrs`, or importlib behavior.

Removed forwarding packages and compatibility namespaces MUST NOT appear in active package sources,
package metadata, README examples, or public import contracts.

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

The portability proof gates now enforce removed-namespace absence rather than wrapper usage. They
fail active removed-compatibility imports or source directories and direct maintainers to stdlib,
direct dependencies, or concrete `di_effect_*` modules.

## Consequences

- No caller-preservation shell is provided for removed compatibility namespaces.
- Wrapper tests for removed stdlib helpers are deleted.
- Active documentation and examples name direct stdlib APIs, direct `attrs`, or core runtime
  modules.
- Historical release notes and archived OpenSpec changes may still describe removed packages as
  historical evidence, but active guidance must not route new work through them.

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                                              | Impact                                                                                                            | Evidence                                                                        |
| ------- | ---------- | ------------ | ------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| 2.3     | 2026-07-14 | Clarified    | Clarify the retired compatibility-boundary language without changing the Python 3.12 runtime-floor decision. | Align the accepted ADR wording with the active runtime-authority refactor while preserving the decision identity. | [Decision](#decision) + [Constraints](#constraints) + [Governance](#governance) |
| 2.2     | 2026-05-22 | Clarified    | Record foundation boundary ledger history                                                                    | Narrows interpretation without expanding the decision authority.                                                  | [Decision Change Ledger](#decision-change-ledger) + [Constraints](#constraints) |
| 2.1     | 2026-05-22 | Amended      | Remove runtime boundary package                                                                              | Changes active ruling while preserving the decision identity.                                                     | [Decision](#decision) + [Runtime Ownership](#runtime-ownership)                 |
| 2.0     | 2026-05-22 | Amended      | Update Python runtime boundary                                                                               | Changes active ruling while preserving the decision identity.                                                     | [Runtime Ownership](#runtime-ownership) + [Governance](#governance)             |
