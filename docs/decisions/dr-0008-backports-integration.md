---
subject: di-effect:decision:dr-0008
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/pyproject.toml
    - ../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
decision_id: DR-0008
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0008: Backports Integration Retired

## Context

The runtime once reached standard-library helpers through local backport wrappers. The supported
Python floor now provides every operation those wrappers supplied. Keeping the wrappers would
create a second authority for imports and dependencies.

Five constraints frame the decision:

- Python 3.12 is the runtime floor. Active runtime code gets no local wrapper around a
  standard-library module.
- Value objects import `attrs` directly, and each package that imports `attrs` declares it.
- Persistent map selection belongs to `di_effect_core.runtime.maps.backend`, as
  [DR-0032](dr-0032-python-portability-boundary.md) rules.
- Active source, package metadata, README examples and public import contracts do not route
  through a removed compatibility namespace.
- Active guidance names a standard-library API, a direct dependency or a concrete `di_effect_*`
  owner.

## Decision

Backport integration is retired for active runtime surfaces. The runtime floor is Python 3.12, so
repository code calls the standard library directly and does not route through a local backport
wrapper package.

Each concern has one canonical form:

| Concern               | Canonical form                        |
| --------------------- | ------------------------------------- |
| Cache helpers         | `functools.cache`, `cached_property`  |
| Context helpers       | `contextlib`                          |
| Dispatch              | `functools.singledispatchmethod`      |
| Import metadata       | `importlib.metadata`                  |
| Import resources      | `importlib.resources`                 |
| Graph sorting         | `graphlib`                            |
| Path helpers          | `pathlib` methods                     |
| String helpers        | native `str` methods                  |
| TOML parsing          | `tomllib`                             |
| Time zones            | `zoneinfo`                            |
| Value objects         | direct `attrs` imports                |
| Persistent map choice | `di_effect_core.runtime.maps.backend` |

Four rules follow:

- Do not add a local wrapper around a standard-library module or a backport.
- Do not add a removed compatibility import or source directory.
- Declare each third-party dependency in the package that imports it.
- Keep an optional provider import behind the optional-dependency helpers when the provider may be
  absent at run time.

## Alternatives Rejected

The record rejects one alternative: keeping the local backport wrappers. Until 2026-05-22 the
record ruled the opposite. Runtime code then imported these helpers through a local compatibility
package, which used the standard library where it could and a backport distribution elsewhere.
With Python 3.12 as the floor the fallback has nothing left to do. The package would remain only as
a second place that decides imports and dependencies.

The record names no other alternative. A wrapper is not reinstated without a separate decision on
the supported runtime.

## Consequences and Boundary

Each runtime behavior has a direct owner: the standard library, a declared dependency, or a
concrete `di_effect_*` module.

The floor and the dependency rule are checked. The rule against wrappers rests on review, except that
a contract refuses an import of the removed packages:

- Each package manifest declares the floor under `requires-python`. The Nox session `lint` runs Ruff
  with the `py312` target, and the session `tests` runs on Python 3.12, 3.13 and 3.14.
- The Nox session `deps` runs deptry on each package against its own manifest. It fails a package
  that imports a third-party module which that manifest does not declare, so no package can hide
  such an import behind another internal package.
- Since 2026-11-29 the import contract `no-removed-distribution` refuses an import of the removed
  forwarding packages `di_effect_compat` and `di_effect_foundation` and of every module below them.

The boundary of the record:

- Its scope is the Python runtime of [di-effect-core](../../packages/di-effect-core/README.md). Its
  rules on imports and declarations are written for all repository code.
- Historical release notes and archived OpenSpec material may keep old package names as evidence.

## Evidence and Revisit

The kept owners of these facts are:

- The floor: `requires-python` in every package manifest, for example
  [`packages/di-effect-core/pyproject.toml`](../../packages/di-effect-core/pyproject.toml).
- Persistent map choice:
  [`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py).
- TOML: `tomllib` where a file is read;
  [`formats/toml.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/formats/toml.py)
  in `di_effect_stdlib` writes TOML.
- The optional-dependency helpers:
  [`optional/core.py`](../../packages/di-effect-core/src/di_effect_core/optional/core.py).
- The checks: the sessions `lint`, `deps` and `tests` in [`noxfile.py`](../../noxfile.py), with the
  deptry settings in [`policy.toml`](../../.config/checks/deptry/policy.toml).
- The same rules for contributors: [CONTRIBUTING.md](../../CONTRIBUTING.md).

Checked on 2026-11-15, the code stands against the decision as follows:

- No module under `packages/` imports a backport distribution or a removed wrapper namespace; the
  import contract above refuses the retired forwarding packages, and the checks that named them
  before it left with the repository tooling on 2026-11-14.

Revisit if the supported Python floor changes or an active import still needs a removed backport
namespace.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record
changed as follows:

| Version | Date       | Class     | Change                                                                                   |
| ------- | ---------- | --------- | ---------------------------------------------------------------------------------------- |
| 4.3     | 2026-12-01 | Amended   | TOML read with `tomllib`; read-only loader gone; a contract names the retired namespaces |
| 4.2     | 2026-05-22 | Clarified | Record backport retirement ledger history                                                |
| 4.1     | 2026-05-22 | Amended   | Remove local backport wrapper boundary                                                   |
| 4.0     | 2026-05-22 | Amended   | Update Python runtime backport boundary                                                  |
