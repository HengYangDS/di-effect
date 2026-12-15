---
subject: di-effect:decision:dr-0021
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-stdlib/src/di_effect_stdlib/casting/parse.py
    - ../../packages/di-effect-stdlib/src/di_effect_stdlib/config/base.py
decision_id: DR-0021
decision_status: accepted
owner: architecture-committee
date: 2026-01-22
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0021: Configuration Adapter and Syntax Sugar Specification

## Context

Enterprises often require configuration-driven DI and policy setup. A pure DSL can weaken type
safety, while pure code can be too rigid for configuration-heavy environments.

The ecosystem already provides mature configuration and validation libraries (dynaconf,
python-dotenv, marshmallow, Pydantic). Reusing them reduces risk and accelerates adoption.

The question is whether the framework should provide a configuration adapter or a syntax sugar layer
without compromising type safety. Two invariants shape the answer:

- Core purity: the semantics of the core Effect remain unchanged.
- Type safety: configuration is validated before execution.

The record also requires six properties:

- Optional configuration-driven setup.
- A clear boundary between the config layer and the core APIs.
- Validation and mapping tools for configuration input.
- Standard formats (TOML, JSON, .env) with standard-library parsers or admitted optional packages,
  never custom parsers.
- Configuration mapped into typed [`attrs.frozen`](https://www.attrs.org/en/stable/api.html) objects
  before execution.
- Layered configuration (defaults, environment overrides, secrets) without custom DSLs.

It rests on three assumptions:

- Optional layer: the config adapter is opt-in, and the core runs without it.
- Validation first: configuration is validated before
  [Injector](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py) execution.
- Typed models: configuration maps to `attrs.frozen` or validated models.

The record sets four constraints of its own:

- Public APIs keep explicit type hints.
- Configuration is an extension layer, not core.
- Config loading reuses dynaconf and python-dotenv, and validation uses marshmallow or Pydantic,
  through the optional extras `config` and `validation`.
- Parsing uses the standard-library parsers where they exist and optional dependencies for other
  formats. It adds no local parser or backport wrapper.

Other owners set the remaining constraints, and this record refers to them without restating them:

- Config errors are framework errors ([DR-0028](dr-0028-error-channel-policy.md)) and must be
  safe-loggable ([DR-0011](dr-0011-observability-strategy.md),
  [DR-0026](dr-0026-serialization-strategy.md)).
- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-stdlib/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
  The [core manifest](../../packages/di-effect-core/pyproject.toml) declares the same range.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after a new
  ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use `attrs.frozen`, never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- The package manifests own the dependency ranges.

The boundary of the record:

- It defines the config adapter layer and the syntax sugar policy for configuration. Operator syntax
  sugar belongs to [DR-0022](dr-0022-operator-overloading.md), and the
  [`Effect`](../../packages/di-effect-core/src/di_effect_core/effect/core.py) semantics stay
  unchanged.
- It is a core record for [di-effect-core](../../packages/di-effect-core/README.md), and the adapter
  itself lives in `di_effect_stdlib`.
- No custom DSL: the core holds no proprietary syntax.
- No runtime reload: live configuration reloads are out of scope.
- No embedded secrets: secret management stays external.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Decision

The framework provides an optional config adapter layer that reuses mature libraries, and the core
holds no custom DSL. Each invariant leads to one half of the design:

| Invariant   | Design                                      |
| ----------- | ------------------------------------------- |
| Core purity | The config layer lives outside core         |
| Type safety | Configuration is validated before execution |

Three notes complete the choice:

- The config layer parses TOML, JSON and .env through the standard library and optional
  dependencies.
- YAML parsing is out of core scope. A user may supply a parser when the relevant scope requires
  one.
- The adapter maps configuration to typed `attrs.frozen` models or validated models before
  `Injector` execution. Schema validation stays outside the core, and the user chooses it explicitly
  (marshmallow or Pydantic).

Two rules follow:

1. Use the config layer for deployment-time wiring.
2. Keep the core types and composition in code.

Prefer explicit code for core logic and external configuration libraries for validation. The
selected form gives configuration usability without polluting the core semantics. It costs
validation and mapping utilities.

## Alternatives Rejected

The record weighed two other forms and adopted neither. A design note of 2026-06-08 rejected a
third, and the record holds it since 2026-11-16, when the note left the tree.

| Option                         | In its favor                                         | Why it was rejected                                                             |
| ------------------------------ | ---------------------------------------------------- | ------------------------------------------------------------------------------- |
| Full DSL                       | Config-driven workflows                              | Weak type safety and harder debugging                                           |
| Code-only                      | Strong typing                                        | Less flexible for large deployments                                             |
| A settings library in the core | A ready settings provider for applications, services | The core would import a validation library; no case shows the layers fall short |

The record rejects the full DSL for two reasons. A pure DSL can weaken type safety, and it makes
debugging harder.

The settings library of the note was `pydantic-settings`, which requires Pydantic. It is not part of
the core and it does not decide what a configuration value means. It stays possible at the edge, as
the settings provider of an application, a service or an adapter, once a demonstrated case shows
that the layers of this record (overrides, environment, named mappings and defaults over TOML, JSON
and .env files) are not enough. No package manifest declares it; the lock holds it only because
other distributions require it.

## Consequences and Boundary

The decision has two advantages:

- Flexibility: it supports enterprise configuration workflows.
- Safety: validation separates config errors from runtime logic.

It carries three risks:

| Risk              | Impact                | Level  | Mitigation                                      |
| ----------------- | --------------------- | ------ | ----------------------------------------------- |
| Config-code drift | Debugging complexity  | Medium | Mapping tools and documentation                 |
| Type info loss    | Runtime errors        | Medium | Schema validation in the config layer           |
| DIY DSL creep     | Maintenance and drift | Medium | Enforce library reuse and reject custom parsers |

Config validation happens before Injector execution. Config errors use framework exceptions
([DR-0007](dr-0007-exceptions-implementation.md)). Config parsing and validation live outside the
core, and only typed adapters reach the Injector. The
[appendix](dr-0021-config-dsl-syntax-sugar/appendix.md) holds the boundary diagram.

## Evidence and Revisit

The kept owners of these facts are:

- The parsing helpers: `parse_json_safe` and `parse_list_from_str` in
  [`casting/parse.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/casting/parse.py).
- The typed adapter: `BaseConfig` in
  [`config/base.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/config/base.py), which
  populates typed fields from overrides, environment variables and defaults.
- The format loaders:
  [`loaders/dispatch.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/dispatch.py)
  maps `.json`, `.toml` and `.env` to loader functions. The TOML loader calls `tomllib`, and the
  JSON loaders call the `json` module.
- The layered sources:
  [`sources/core.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/config/sources/core.py)
  registers overrides, environment, named mappings and defaults in that priority order.
- The extras: `config` declares dynaconf and python-dotenv, `validation` declares marshmallow and
  Pydantic, and separate `marshmallow` and `pydantic` extras exist, in the
  [stdlib manifest](../../packages/di-effect-stdlib/pyproject.toml).

Checked on 2026-11-15, the code stands against the decision as follows:

- The core holds no config package: its helpers moved to `di_effect_stdlib.casting.parse` and
  `di_effect_stdlib.config.environ` in 0.5.0. The typed adapter, the loaders and the layered sources
  live in `di_effect_stdlib.config`.
- No file under `packages` imports dynaconf, python-dotenv, marshmallow or Pydantic. The loaders
  reach them through the optional-dependency probe: `load_dynaconf_settings` in
  [`loaders/core.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py)
  raises `ConfigError` when dynaconf is absent, and `load_env_file` in
  [`formats/dotenv.py`](../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/formats/dotenv.py)
  raises `ConfigError` when python-dotenv is absent.
- The `pydantic` extra declares Pydantic 2 (`pydantic>=2.13.4`), and the loader refuses a model that
  has only `parse_obj`.
- `BaseConfig` populates fields by type hint from a strategy registry: overrides, then environment,
  then named mappings, then defaults. A value that does not cast raises `ConfigError`, which derives
  from `Error` in
  [`exceptions/configuration/config.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/configuration/config.py).
  A probe populated a subclass from a dictionary and from an environment variable and saw the
  `ConfigError` for an uncastable value.
- The populated object is a plain class that refuses assignment and deletion with `AttributeError`
  once it is populated. The `attrs.frozen` requirement binds the config source classes and the
  injector configuration models, such as `DIConfig` in
  [`injector/config.py`](../../packages/di-effect-core/src/di_effect_core/injector/config.py), not
  the adapter's instances.

The original record carried four sketches: a config adapter, a dynaconf integration, a layered
config pipeline and a Pydantic model. The first three sketch objects and helpers the code does not
have, and the pipeline sketch defines `load_toml` itself, which the record forbids. The sketches
were dropped, and the rules they carried stay in Decision and Consequences and Boundary.

Tests: [`test_casting_parse.py`](../../tests/unit/di_effect_stdlib/test_casting_parse.py),
[`test_environ.py`](../../tests/unit/di_effect_stdlib/test_environ.py) and the stdlib config tests
under `tests/unit/di_effect_stdlib/` exercise the helpers and the adapter.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the five-layer effect architecture,
[DR-0017](dr-0017-hkt-simulation.md) for the rejected type-class simulation,
[DR-0022](dr-0022-operator-overloading.md) for the operator syntax sugar boundary,
[DR-0026](dr-0026-serialization-strategy.md) for the safe encoding contract and
[DR-0028](dr-0028-error-channel-policy.md) for the error channel policy. The libraries are
[dynaconf](https://www.dynaconf.com/), [python-dotenv](https://pypi.org/project/python-dotenv/),
[marshmallow](https://marshmallow.readthedocs.io/en/latest/) and
[Pydantic](https://pypi.org/project/pydantic/).

Revisit if a demonstrated configuration use case cannot map native formats to typed models outside
the core, or if validation would become a mandatory core DSL dependency.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record changed
as follows:

| Version | Date       | Class    | Change                                                                         |
| ------- | ---------- | -------- | ------------------------------------------------------------------------------ |
| 2.4     | 2026-12-01 | Amended  | No hand-written `.env` parser; config helpers in stdlib; a frozen `BaseConfig` |
| 2.3     | 2026-11-16 | Amended  | Record a settings library in the core as a rejected form                       |
| 2.2     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC                                |
| 1.0     | 2026-01-22 | Accepted | Initial hybrid approach                                                        |
