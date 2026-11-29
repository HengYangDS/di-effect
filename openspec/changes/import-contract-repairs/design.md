# Design: Check Imports Of Removed Names And Of Optional Vendor SDKs

## Context

See `proposal.md` for why. The facts below were read on 2026-11-29 at `dev` commit `033b6fedf`.

- `no-removed-distribution` in `.config/checks/import-linter/import-linter.toml` forbids
  `di_effect_tooling`, `di_effect_contracts`, `di_effect_surface`, `di_effect_ai` and
  `di_effect_security` to the nine packages. The file sets `include_external_packages = true`, and
  import-linter accepts a forbidden module that is not installed: none of the five is, and the contract
  passes. DR-0020 records the removal of the forwarding packages `di-effect-compat` (2026-05-20) and
  `di-effect-foundation` (2026-05-22); DR-0040 lists nineteen historical package names.
- The nine manifests declare 61 third-party distributions in extras. The package catalog of
  `di-effect-core` (`di_effect_core.optional._catalog.packages`, read through
  `di_effect_core.optional.catalog`) holds 62 records, each with a distribution and its import path.
  Every distribution of an extra has one except `immutables`, an extra of `di-effect-core`.
  Distributions that only a base dependency names, such as `pyrsistent`, `pluggy` and `pytest`, have
  none.
- No package module imports one of those 61 distributions with an import statement outside a
  type-checking block (the experiment of decision 10 found the same with a forbidden contract).
- A package loads an optional dependency in one of three ways:
  - Through its own registry: a record binds a catalog record to an extra of the same package, and
    helpers such as `require_<package>_dependency` load it. Each helper is called only inside the
    package that defines it. Ten tests, one per registry, and
    `tests/unit/di_effect_core/test_optional_extras.py` check that each record's extra exists in the
    registry's own manifest and lists the record's requirement.
  - By a literal name: thirteen calls of `import_sdk`, `importlib.import_module` or `__import__`
    (`airflow`, `dagster` and `prefect` in `di-effect-orchestration`; `pyrsistent`, `immutables` and
    one module of its own in `di-effect-core`; `structlog` and `rich` in `di-effect-stdlib`; `pluggy`
    and `pytest` in `di-effect-test`). Nothing checks them.
  - By a name built from a module the code already holds: nine calls in `di-effect-governance` load a
    submodule of the DataHub, OpenMetadata or OpenLineage module that its registry loaded.
- Kafka is loaded in three packages: `di_effect_adapters.messaging.kafka` publishes event envelopes,
  `di_effect_orchestration.stream.kafka` creates consumers and producers, and
  `di_effect_data.io.streaming.kafka` reads a pipeline stream. `di_effect_orchestration.stream.rabbitmq`
  opens RabbitMQ connections. Besides their own tests, the two orchestration modules are called by the
  example `examples/data_platform/ingestion/connectors/database.py` and named by the guides
  `connectors.md`, `adapters.md` and `application-patterns.md` and by the package README.

## Goals / Non-Goals

**Goals:**

- An import of any package that the repository removed fails the `imports` session.
- A module that imports an optional vendor SDK with an import statement, or loads by name a module of
  a distribution that its package does not declare, fails the unit suite, which names the module and
  the line.
- Each fact that the checks use has one source: the manifests for what a package declares, the package
  catalog for which import path a distribution provides.

**Non-Goals:**

- Moving a module between packages; the per-module judgement below defers what it finds.
- Checking the registries again; their eleven tests do it.
- The rulings of the records that U13 and U18 cite: `decision-record-amendments` amends those of
  DR-0008, DR-0040 and DR-0041, and no admitted Change amends DR-0032's.

## Decisions

- **The removed names join the contract that already forbids removed names.** 21 names enter
  `no-removed-distribution`: `di_effect_compat`, `di_effect_foundation`, and the module form of the
  nineteen names of DR-0040 (`di_effect_async`, `di_effect_collections`, `di_effect_fp`,
  `di_effect_serialization`, `di_effect_system`, `di_effect_text`, `di_effect_validators`,
  `di_effect_dataeng`, `di_effect_dataframe`, `di_effect_distributed`, `di_effect_events`,
  `di_effect_reactive`, `di_effect_saga`, `di_effect_stream`, `di_effect_db`, `di_effect_cloud`,
  `di_effect_api`, `di_effect_web`, `di_effect_perf`). A subpackage of the same name, such as
  `di_effect_core.events`, is not touched: the contract forbids top-level modules and what is below
  them. The contract is the check of the scenario "an import of a retired package fails" that the
  Change `tooling-core-runtime-convergence` adds to `layer-direction`. Alternative: a test that derives
  the names from the records. Rejected: the records are prose.
- **One test module holds the vendor rules, derived from the manifests and the catalog.** Decision 10
  named an import-linter contract built from the vendor roots of the extras for the import-statement
  rule. The contract would keep a second, hand-written list of import roots beside the catalog, and it
  would forbid a distribution to a package that declares it as a base dependency. The test derives the
  roots, so a new extra is covered once its manifest line and its catalog record exist, and a third
  test refuses an extra without a record. It skips type-checking blocks and relative imports, as the
  `imports` session excludes type-checking imports. The maintainer took this form under the owner's
  delegation for the repairs.
- **A module maps to distributions through the catalog's longest import path.** `opentelemetry.sdk`
  maps to `opentelemetry-sdk`, `opentelemetry` to `opentelemetry-api`, and `dateutil.tz` to every
  record under `dateutil`. A root that no record names maps to the distribution of its own normalized
  name, which covers `pyrsistent`, `pluggy`, `pytest` and the `di_effect_*` packages. A load by name
  passes when its own package declares one of the distributions, as a base dependency or in an extra,
  or is that distribution; so a load of a removed package, or of a di-effect package that its own
  package does not depend on, fails. A name built from a module the code holds is not a literal and is
  not checked: its root came through a registry. A call whose name is a parameter, such as
  `import_sdk` itself, is the mechanism, not a site.
- **The catalog gains a record for `immutables`.** It is the one extra without one; its import path is
  its name, its version the manifest's floor. Alternative: an exception list in the test, which would
  be a second place to remember.
- **The checks are a repository test, beside the audit policy test.** `tests/unit/repository/` holds
  the tests of rules that span the packages; the test runs in every `tests-*` session and needs no
  optional dependency installed, because it reads source, manifests and the catalog only.
  `CONTRIBUTING.md` names it in convention 11, beside the other manifest tests.
- **The per-module judgement that decision 10 left to this unit.** By its rule, `di-effect-adapters`
  holds the bindings to databases, object stores, caches and brokers, and a domain package the client
  of its own service:
  - The orchestration platforms (Airflow, Dagster, Prefect, DolphinScheduler): clients of the
    orchestration services; they stay.
  - The governance catalog and lineage clients (DataHub, OpenMetadata, OpenLineage): clients of the
    governance services; they stay.
  - Observability (OpenTelemetry, Prometheus, psutil, structlog): clients of observability backends
    and in-process probes; they stay.
  - The data engines and libraries (Dask, Ray, dbt, Great Expectations, pandas, Polars, PyArrow,
    NumPy, croniter): the data platform's own engines and in-process libraries; they stay.
  - `rx` in `di_effect_orchestration.patterns`: an in-process library, not a service; it stays.
  - `di_effect_orchestration.stream.kafka` and `.rabbitmq`: bindings to brokers outside
    `di-effect-adapters`, used by one example, three guides and the package README; they move to
    `di-effect-adapters` or leave.
  - The pipeline connectors of `di-effect-data` (`io.streaming.kafka`, `io.connectors.network`,
    `io.storage`): sources and sinks over brokers and stores. Whether a pipeline connector is the
    data platform's own client or a binding is a reading that the rule does not settle.

  The last two items change public modules that examples and guides use, and are not checks, so they
  go to group D, which holds `di-effect-adapters` and `di-effect-orchestration`: its design puts each
  of them to the owner before it changes anything. The decisions page and group D's line in the
  proposal of `ruling-and-code-repairs` record the judgement and the deferral.

## Risks / Trade-offs

- [A package calls another package's registry helper and loads what the other manifest declares] → no
  test refuses it; none does so today, and the layer contract limits which packages could.
- [A load by keyword (`import_module(name=...)`), through an alias of a loader, or of a name held in a
  constant escapes the literal-name test] → the packages use none of these forms; `import_sdk` with a
  literal is the boundary that SDK code uses.
- [A root without a catalog record maps to the distribution of the same name] → only base dependencies
  and di-effect packages take this path, since every extra must have a record, and a wrong mapping
  fails loudly rather than passing.

## Migration Plan

None: no behaviour of the packages changes but the one catalog record.

## Open Questions

None for this Change. The two deferred items of the judgement are group D's.
