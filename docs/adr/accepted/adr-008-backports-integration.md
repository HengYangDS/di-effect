---
id: ADR-008-backports-integration
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 4.0
decision_changed: 2026-05-22
record_reviewed: 2026-05-22
summary: Backports Integration Retired
supersedes:
superseded_by:
links:
---

# ADR-008: Backports Integration Retired

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 4.0
- **Decision Change Date**: 2026-05-22
- **Record Review Date**: 2026-05-22
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Python runtime
- **Reference map**: [ADR Index](../adr-index.md)

## Decision

Backport integration is retired for active runtime surfaces. The active runtime floor is Python
3.12, so repository code uses stdlib APIs directly and does not route through a local backport
wrapper package.

## Canonical Forms

| Concern               | Canonical form                         |
| --------------------- | -------------------------------------- |
| Cache helpers         | `functools.cache`, `cached_property`   |
| Context helpers       | `contextlib`                           |
| Dispatch              | `functools.singledispatchmethod`       |
| Import metadata       | `importlib.metadata`                   |
| Import resources      | `importlib.resources`                  |
| Graph sorting         | `graphlib`                             |
| Path helpers          | `pathlib` methods                      |
| String helpers        | native `str` methods                   |
| TOML parsing          | `tomllib` through the TOML loader      |
| Time zones            | `zoneinfo`                             |
| Value objects         | direct `attrs` imports                 |
| Persistent map choice | `di_effect_core.runtime.maps.backend`   |

## Rules

- Do not add local stdlib/backport wrappers.
- Do not add `di_effect_foundation` imports or source directories.
- Declare third-party dependencies in the package that imports them.
- Keep optional provider imports behind the optional-dependency helpers when runtime absence is
  valid.

## Consequences

The old compatibility package no longer owns runtime behavior. Proof gates now protect against
reintroducing the retired namespace and against package metadata hiding direct third-party imports
behind another internal package.
