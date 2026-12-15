---
subject: di-effect:decision:dr-0032
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/pyproject.toml
    - ../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
decision_id: DR-0032
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-07-14
record_reviewed: 2026-11-29
---

# DR-0032: Python Runtime Boundary

## Context

The Python 3.12 baseline and direct dependency declarations make local forwarding packages
unnecessary. Runtime portability must stay with standard-library APIs and concrete owners, not with
compatibility namespaces.

The question is where each runtime primitive lives once the forwarding packages are gone, and what
the repository may still name. The record answers with a floor, an owner table and a dependency
policy.

## Decision

Python 3.14 is the runtime floor, and the supported range is `>=3.14,<3.15`; the ceiling may be
raised later. The repository imports Python 3.14 standard-library APIs directly, and it keeps no
local forwarding package for the standard library, `attrs` or importlib behavior.

A removed forwarding package or compatibility namespace must not appear in an active package source,
in package metadata, in a README example or in a public import contract.

Each runtime concern has one canonical owner:

| Concern                   | Canonical owner                                        |
| ------------------------- | ------------------------------------------------------ |
| Value objects             | Direct `attrs` imports with a package-local dependency |
| Cache helpers             | `functools`                                            |
| Context managers          | `contextlib`                                           |
| Date and time ISO parsing | `datetime.date` and `datetime.datetime`                |
| Import metadata           | `importlib.metadata`                                   |
| Import resources          | `importlib.resources`                                  |
| Path helpers              | `pathlib`                                              |
| Shell joining             | `shlex`                                                |
| TOML parsing              | `tomllib` inside the canonical TOML loader             |
| Time zones                | `zoneinfo`                                             |
| Persistent map selection  | `di_effect_core.runtime.maps.backend`                  |
| Dynamic typing helpers    | `di_effect_core.typing.dynamic`                        |
| SDK boundary helpers      | `di_effect_core.runtime.sdk.boundary`                  |

Five rules follow:

- Use an available standard-library API directly.
- Add no forwarding package, forwarding module, alias shell or caller-preservation wrapper for a
  removed runtime surface.
- Declare the third-party dependencies that a package imports, and give a package that imports
  `attrs` a package-local `attrs` dependency.
- Give a runtime primitive that is still useful a concrete owner, such as
  `di_effect_core.runtime.maps.backend`, `di_effect_core.typing.dynamic` or
  `di_effect_core.runtime.sdk.boundary`.
- Name no removed compatibility namespace in an active source, a package manifest, a README example
  or a public import contract.

`di-effect-core` owns `pyrsistent` and the optional `immutables` extra that accelerates the map
backend.

## Alternatives Rejected

The record names one alternative: keep the forwarding packages. It states one reason. The Python
3.12 baseline and direct dependency declarations make those packages unnecessary, so a forwarding
layer would keep a second place that decides imports and dependencies.

The record names no other alternative and gives no reason against any other.

## Consequences and Boundary

The boundary of the record:

- Its scope is the Python runtime boundary of
  [di-effect-core](../../packages/di-effect-core/README.md), and its rules on imports are written
  for all repository code.
- No caller-preservation shell is provided for a removed compatibility namespace.
- The wrapper tests for the removed standard-library helpers are deleted.
- Active documentation and examples name a direct standard-library API, direct `attrs` or a core
  runtime module.
- Historical release notes and archived OpenSpec changes may still describe a removed package as
  historical evidence, but active guidance routes no new work through one.
- The compatibility note "Python 3.12 is the runtime floor" in records written before 2026-12-04
  describes the range at their date, not the range now; this record rules the range.

## Evidence and Revisit

The kept owners of these facts are:

- The floor and the supported range: `requires-python` in the package manifests, for example
  [`packages/di-effect-core/pyproject.toml`](../../packages/di-effect-core/pyproject.toml) with
  `>=3.14,<3.15`.
- The interpreters the tests run on: the `python` list of the toolchain,
  [`.config/mise/config.toml`](../../.config/mise/config.toml), Python 3.14 alone, from which
  [`noxfile.py`](../../noxfile.py) takes its `tests` sessions.
- The map backend:
  [`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py).
- The dynamic typing helpers:
  [`typing/dynamic.py`](../../packages/di-effect-core/src/di_effect_core/typing/dynamic.py).
- The SDK boundary helpers:
  [`runtime/sdk/boundary.py`](../../packages/di-effect-core/src/di_effect_core/runtime/sdk/boundary.py).
- The dependency policy: the `dependencies` and `optional-dependencies` of
  [`packages/di-effect-core/pyproject.toml`](../../packages/di-effect-core/pyproject.toml), which
  declares `pyrsistent` and the `immutables` extra.
- The removed-distribution ban:
  [`.config/checks/import-linter/import-linter.toml`](../../.config/checks/import-linter/import-linter.toml),
  whose `no-removed-distribution` contract forbids nine packages to import 26 removed names, 21 of
  them since 2026-11-29, the forwarding packages `di_effect_compat` and `di_effect_foundation` among
  them.
- The same rules for contributors: [CONTRIBUTING.md](../../CONTRIBUTING.md).

Checked on 2026-11-15, the code stands against the decision as follows:

- No file under `packages` imports a removed namespace, and none names one in its text. Nine
  packages import `di_effect_core`, which is the positive control for the same search.
- The three named concrete owners exist at the paths above.
- The `attrs` rule holds the form the record gives it: each package that imports `attrs` declares it
  in its manifest ([DR-0008](dr-0008-backports-integration.md) states the same check).
- The portability proof gates that the record describes are gone. The configuration file that held
  them, `.config/tooling/repo/python_portability_authority.toml`, was deleted on 2026-11-14 with the
  tooling distribution. No kept check enforces the absence of a removed compatibility namespace as a
  source directory. The `no-removed-distribution` contract fails an import of any of the 26 removed
  names that it lists as `forbidden_modules`, 21 of them since 2026-11-29, the two forwarding
  packages among them, and the Nox session `imports` runs that contract through `lint-imports`. The
  last shell script that read the deleted file, `.config/ci/scripts/check_python_runtime.sh`, left
  the tree on 2026-11-21.

The original record pointed its current owner at the deleted configuration file. Its governance
paragraph described gates that no longer exist, so both were replaced by the facts above.

Related records: [DR-0008](dr-0008-backports-integration.md) retires the runtime backports under
this boundary, and [DR-0025](dr-0025-optional-dependencies.md) places optional third-party packages
behind the optional-dependency helpers.

Revisit if the supported Python floor changes, or if a required standard-library, `attrs`,
map-backend, dynamic-typing or SDK boundary operation cannot be provided by its direct native owner.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class     | Change                                                     |
| ------- | ---------- | --------- | ---------------------------------------------------------- |
| 2.4     | 2026-12-04 | Amended   | Raise the runtime floor to Python 3.14, ceiling below 3.15 |
| 2.3     | 2026-07-14 | Clarified | Clarify the retired compatibility-boundary language        |
| 2.2     | 2026-05-22 | Clarified | Record the foundation boundary ledger history              |
| 2.1     | 2026-05-22 | Amended   | Remove the runtime boundary package                        |
| 2.0     | 2026-05-22 | Amended   | Update the Python runtime boundary                         |
