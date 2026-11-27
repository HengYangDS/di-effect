---
subject: di-effect:decision:dr-0030
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/keys/identity.py
    - ../../packages/di-effect-core/src/di_effect_core/keys/core.py
decision_id: DR-0030
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0030: Dependency Key Identity Policy

## Context

Enterprise dependency-injection systems commonly mix type-based dependencies with named
configuration entries. Without a strict identity policy, collisions and ambiguous lookups appear,
which breaks reproducibility and auditability.

di-effect-core needs one explicit identity model that is deterministic across codebases, supports
type and name use cases, and produces consistent diagnostics in logs and graph exports.

The record defines how a dependency is identified in the registry, the graph and the injector. It
does not define runtime behavior or business naming conventions. Graph export includes the key
metadata ([DR-0018](dr-0018-graph-persistence.md)), and an error payload carries key diagnostics
([DR-0007](dr-0007-exceptions-implementation.md)).

The core question is how di-effect-core defines dependency identity so that type-based and
name-based keys are explicit, deterministic and collision-safe across the runtime.

Two invariants hold:

- The same dependency resolves to the same key on every run.
- Normalization is deterministic and never heuristic: a bare type becomes a `TypeKey`, and nothing
  else is converted.

The functional requirements are these:

- Type-based registration and resolution.
- Name-based registration and resolution for configuration and aliases.
- A bare Python type as shorthand at an API boundary, normalized to `TypeKey`.
- A canonical, stable string form for observability, graph export and error payloads.
- Explicit aliasing between key kinds when a type and a name namespace are bridged.
- A user-provided display name that does not change key identity.

Two assumptions hold: a Python type object is stable and hashable inside one process, and a
canonical name is case-sensitive and dot-separated.

Four things are non-goals: automatic conversion between a type and a name, inferring a `NameKey`
from a parameter name or a raw string, a global name registry shared across unrelated projects, and
heuristic key guessing or automatic aliasing.

The record sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and this record names which budgets apply.

The constraints are these:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Every package
  manifest declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs
  the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired, and a future
  typing backport needs a new governed Python portability contract
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use `attrs.frozen`, never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the convention.
- Keys are immutable and hashable ([DR-0001](dr-0001-immutability.md)).
- Mature packages and the standard library come first, and no bespoke identity framework is
  written. The package manifest owns the dependency ranges and versions.

## Decision

`DepKey` is the union of `TypeKey` and `NameKey`, with explicit aliasing, deterministic
normalization at the API boundary and one canonical string identity.

The design guarantees the invariants as follows:

| Invariant              | How the design guarantees it                                                         |
| ---------------------- | ------------------------------------------------------------------------------------ |
| Deterministic identity | Explicit key wrappers with a canonical identity                                      |
| Explicitness           | A bare type becomes `TypeKey`; there is no implicit conversion between type and name |

Each component maps to one structure:

| Component | Data structure                                   | Reason                          |
| --------- | ------------------------------------------------ | ------------------------------- |
| DepKey    | Union of `TypeKey` and `NameKey`                 | Explicit key type boundary      |
| TypeKey   | `attrs.frozen` wrapper around a type             | Stable, hashable identity       |
| NameKey   | `attrs.frozen` wrapper around a canonical string | Stable, collision-safe names    |
| Path      | Tuple of segments that becomes a `NameKey`       | Deterministic naming from paths |
| Alias map | Map from `DepKey` to `DepKey`                    | Explicit bridge between kinds   |

The rules that follow:

- `TypeKey` uses the type object as its identity, and its canonical string is the module and the
  qualified name.
- `NameKey` uses a canonical dot-separated string that is case-sensitive and normalized by
  removing empty segments. A display name can be given and is preserved.
- `Path` is a sequence of name segments, and turning a path into a `NameKey` is a pure function.
- An alias is explicit and is stored with the registry. There is no automatic conversion between
  key kinds.
- A public API may accept a bare Python type as shorthand for `TypeKey`. Internal storage is always
  a `DepKey`.

The selection guidance follows the same split. A `TypeKey` serves type-based registration and
constructor injection. A `NameKey` serves a configuration-driven or alias-based dependency. A `Path`
builds a hierarchical name, instead of manual string concatenation. Aliasing bridges the two kinds,
and implicit conversion is never the bridge. A bare type is allowed at an API boundary, and a raw
string is never accepted where a `NameKey` is required.

The derivation is short: deterministic identity leads to the explicit key wrappers, and
explicitness leads to deterministic normalization in one direction plus an alias map for the bridge.

Keys are immutable wrappers, and the runtime modules depend only on `DepKey`. That is the boundary
of the design: `Registry`, `DependencyGraph` and `Injector` see the key type, not the concrete
wrapper's storage.

## Alternatives Rejected

The record rejects three alternatives:

| Option                                    | Assessment                 | Outcome     |
| ----------------------------------------- | -------------------------- | ----------- |
| Raw type keys only                        | No named dependencies      | Not adopted |
| Raw string keys only                      | Weak typing and collisions | Not adopted |
| Implicit conversion between type and name | Hidden behavior and drift  | Not adopted |

The rationale gives each reason. Raw types are simple and fast for type-based injection, and they
cannot express a configuration entry or a named dependency, and they collide for a non-type
resource. Raw strings are flexible and readable, and they lose type safety and weaken static
tooling. Explicit wrappers cost a little verbosity in user code in exchange for deterministic
identity, explicit boundaries and a safe bridge between the two namespaces.

## Consequences and Boundary

The decision has three advantages:

- Deterministic identity: dependency resolution is consistent across modules and teams.
- Auditability: clear key type metadata for logs and graph export.
- Type safety and flexibility together: type-based and name-based registration both work.

It carries two risks:

| Risk          | Impact                         | Level  | Mitigation                                |
| ------------- | ------------------------------ | ------ | ----------------------------------------- |
| Key confusion | Wrong key kind used            | Medium | Explicit constructors and naming guidance |
| Alias drift   | Hidden mapping inconsistencies | Medium | One alias store with diagnostics          |

The boundary of the record:

- It defines identity only. Runtime behavior and business naming conventions are other owners'
  decisions.
- A raw string never stands for a `NameKey`, and a name is never inferred from a parameter name.
- No process-wide name registry exists across projects.
- An alias is stored with the registry and resolved inside one registry version, so a reader's
  snapshot keeps the alias map it started with.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the targets.

## Evidence and Revisit

The code owns the keys. `keys/core.py` declares `TypeKey` and `NameKey` as `attrs.frozen` classes
and `DepKey` as their union, and `keys/identity.py` holds the canonical string helpers
`key_kind`, `key_canonical`, `key_id` and `key_display`. `keys/normalize.py` holds the boundary
conversions `ensure_dep_key`, `normalize_dep_key` and `name_key_from_path`, and the alias map is a
second `MapBackend` beside the entries in each `RegistryVersion`, so an alias resolves inside the
snapshot a reader holds.

Checked on 2026-11-15, the code stands against the decision as follows:

- A probe shows `TypeKey` canonical `module.qualname`, display as the qualified name, hashing and
  equality by value, and `key_id` in the form `type:module.qualname`.
- The same probe shows `NameKey` normalizing `config..database.host.` to `config.database.host`,
  keeping case, preserving an explicit display name, and producing `name:canonical` as its
  identifier.
- `normalize_dep_key` turns a bare type into a `TypeKey` and returns an existing `DepKey` unchanged.
  It raises `TypeError` for a raw string, an integer and `None`, which holds the non-goal against
  implicit conversion.
- `ensure_dep_key`, which the registry calls on every internal write, rejects a bare type and a raw
  string with `TypeError`, so the bare-type shorthand exists only at the API boundary and the
  internal storage rule holds there. The graph does not call it and does not normalize:
  `DependencyGraph.add_edge` accepts a bare type and a raw string and stores them as given. That is
  a gap between the ruling and the code, and it is recorded rather than repaired.
- At the injector boundary, `register(Service)` accepts a bare class and resolves it through
  `TypeKey(Service)`, and a `NameKey` registration resolves under its canonical name. An alias from
  a name to another name resolves to the target value, and a type-to-name alias is accepted by the
  same alias method.
- `Path` is a tuple of segments, `normalize_path` drops empty and whitespace-only segments and joins
  the rest with dots, and `name_key_from_path` is a pure function over it.

The record's original appendix held a prototype of `TypeKey` and `NameKey` with a `typ` field, a
`kind` property, no normalization in `NameKey`, and a local `Path` alias with a normalization
function of its own. The kept code differs: the field is `dep_type`, properties are
`canonical`, `module` and `qualname`, `NameKey` normalizes inside its `__attrs_post_init__`, and
`Path` is declared in `keys/core.py` with `normalize_path` in `keys/normalize.py`. The prototype
was illustrative and was dropped, and the diagram moved to the
[appendix](dr-0030-dependency-key-policy/appendix.md).

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0005](dr-0005-scope-abstraction.md) for the Scope abstraction,
[DR-0007](dr-0007-exceptions-implementation.md) for exceptions,
[DR-0009](dr-0009-type-variable-management.md) for type variables,
[DR-0018](dr-0018-graph-persistence.md) for the graph export format,
[DR-0028](dr-0028-error-channel-policy.md) for the error channel and
[DR-0031](dr-0031-field-capability-absorption.md) for field capability absorption.

Revisit if equivalent dependency keys normalize differently, if type identity is lost, or if
`NameKey` normalization changes the case-sensitive canonical identity.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class     | Change                                                        |
| ------- | ---------- | --------- | ------------------------------------------------------------- |
| 1.1     | 2026-01-26 | Clarified | Allow bare type shorthand; clarify normalization and metadata |
| 1.0     | 2026-01-26 | Accepted  | Initial version                                               |
