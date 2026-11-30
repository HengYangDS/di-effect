# Design: Prove The Companion Services The Product Stands Behind

## Context

See `proposal.md` for why and what. The facts below were read on 2026-11-30 at `dev` commit
`687a2abdb`, in the study `docs/research/data-platform-companion-services.md` (read 2026-11-15
against OpenMetadata 2.0.8), in the study `docs/research/role-and-access-model.md` and its
experiments, and on PyPI and the OpenMetadata release page on 2026-11-30.

- Releases. OpenMetadata 2.1.1 is the latest stable release (2026-11-24); its quick-start compose
  runs `openmetadata/server:2.1.1`, `openmetadata/db:2.1.1` (MySQL), Elasticsearch 9.3.0 and a
  one-shot `execute-migrate-all` job, with a heap of 1 GiB for the server, the job and
  Elasticsearch each. The lock holds `openmetadata-ingestion` 2.1.1.0 (2026-11-24), which requires
  `boto3>=1.43.101,<2` and no longer conflicts with the `boto3>=1.43.24` of `di-effect-adapters`;
  it still caps `sqlalchemy<2.1`, `tenacity<10`, `kubernetes<36`, `pydantic<3`,
  `jaraco.functools<4.2.0` and pins six packages exactly.
- OpenMetadata emitter. `catalog/openmetadata.py` builds one flat mapping (`fullyQualifiedName`,
  `service`, `database`, a bare `databaseSchema`, one `owner` string, `tags` as strings, `schema`,
  `extension`) and hands it to the first of four method names that an SDK client has. The server's
  create-table request requires `name`, `databaseSchema` as a qualified name and `columns`, takes
  `owners` as entity references and `tags` as tag labels (`tagFQN`, `labelType`, `source`,
  `state`); service and database are separate entities reached through the schema's qualified name.
  Only a fake client tests the emitter.
- Catalog entries. `CatalogEntry.schema` holds `{"name", "version"}` or `{"fields": [{"name"}]}` in
  the examples; no entry carries typed columns. The tier is the metadata key `catalog.tier` (values
  in use: `gold`, `silver`); no key carries a domain.
- DataHub. The `datahub` extra (`acryl-datahub>=1.6.0`), `catalog/datahub.py`, the example
  `datahub_integration`, its unit tests and an integration test; the `catalog_governance` example
  also builds DataHub payloads, and the integration test asserts on them. The core optional catalog
  names `acryl-datahub` and `openmetadata-ingestion`; the policy registry gives `datahub` as the
  example of one key. No compose file for DataHub exists.
- OpenLineage. `lineage/openlineage.py` defaults the dataset namespace to `default`, the job
  namespace to `di-effect` and the producer to the string `di-effect`; it adds no facet of its own
  except `ir`. The Marquez stack (`tools/lineage/`, amd64 images only) and one service test receive
  an event.
- OpenTelemetry. `plugins/opentelemetry.py` reads `otel.trace` and caches a failure, so it stays off
  until the application imports `opentelemetry.trace`; it starts every span with `start_span`, so no
  span has a parent; it ends a slow span before it adds the `slow_dependency` event; it sets
  `di.dependency`, `di.registry_version` and `di.graph_version` even when they are `None`. Its tests
  use doubles. The study's probe P3 ran the core Collector with an OTLP HTTP receiver and the `file`
  exporter; the core distribution includes that exporter.
- HTTP. `httpx>=0.28.1` is declared by `di-effect-data` alone and imported by no package source; the
  governance package declares no HTTP client.
- Tokens. On an untouched 2.0.8 instance, experiment E13 obtained a bot token through the API alone:
  the admin's login, a password change, a bot user and its bot, `GET /v1/users/token/{id}`.
- Trial on 2.1.1 (2026-11-30, the pinned stack of Decision 6). The admin logs in with the default
  password, with no password change; the seeded `ingestion-bot` holds `IngestionBotRole`, and
  `GET /v1/users/token/{id}` returns its token. A create-table request with typed columns, an owner
  reference, the tags `Region.cn` and `Tier.Tier1` and `domains: ["Finance"]` reads back whole, and an
  owner resolves by name. A COMPLETE event with column lineage posted to `/v1/openlineage/lineage`
  created one edge between two registered tables, which the server matched by dataset name with no
  namespace mapping configured; it reported the job unresolved, because the server never creates a
  pipeline from an OpenLineage event. With the view-all rule and the default role removed, a person
  without a role gets 403 on the table, and the bot still reads, creates tables and posts lineage.

## Goals / Non-Goals

Goals: the governance package registers a table in OpenMetadata over REST with the request the
server documents; lineage events name physical namespaces and carry the facets that a receiver maps;
the OpenTelemetry plugin works with the real SDK; DataHub leaves; service tests prove the table, the
lineage edge and the telemetry against real services.

Non-goals: as the proposal states, the role and access model of the data map, orchestrator stacks,
an exporter owned by the product, a bridge between OpenMetadata and traces, crawlers and the
ingestion container. The kit creates no OpenMetadata service, database, schema, classification or
domain; it registers tables under a schema that exists.

## Decisions

### 1. OpenMetadata over REST with `httpx` (O69)

`catalog/openmetadata.py` loses the SDK dispatch and `build_openmetadata_table_payload`, keeps
`openmetadata_table_fqn`, which the round trip uses to read a table back, and gains three functions:

- `openmetadata_client(host, token, *, timeout)` returns an `httpx.Client` with the base URL
  `<host>/api` and the bearer token; the caller owns and closes it.
- `build_openmetadata_table_request(entry, *, schema_fqn, owners)` returns the create-table request:
  `name`, `databaseSchema`, `description`, `columns`, `owners`, `tags`, `domains`. It is pure.
- `register_openmetadata_table(client, entry, *, schema_fqn)` resolves the entry's owner to an entity
  reference (`GET /v1/users/name/{name}`, then `GET /v1/teams/name/{name}`), builds the request and
  sends `PUT /v1/tables`; it returns the server's table. A status of 400 or more raises with the
  server's message.

The `openmetadata` extra requires `httpx>=0.28.1`, the floor that `di-effect-data` declares, in place
of `openmetadata-ingestion`. The root `pyproject.toml` loses the two conflicts, the pre-release rule
and the comments on the two-pass relock that the SDK needed; the governance manifest loses its
comment on why the extra stays out of `all`, and the extra joins `all`. In `noxfile.py` the audited
environments `workspace` (with `--no-extra openmetadata`) and `openmetadata` collapse into one. The
core optional catalog's record of `openmetadata-ingestion` becomes a record of `httpx` for the extra
`openmetadata`, and the governance registry builds the `openmetadata` integration from it, so
`require_governance_dependency` checks for `httpx`. The owner chose this on 2026-11-30 over keeping
the SDK, which no longer caps boto3 but still caps five packages and pins six.

Compared: the SDK (`openmetadata-ingestion`), whose request classes validate client-side, at the cost
of its caps and pins in every resolution that includes the extra; the standard library's
`urllib.request`, which adds no dependency but no timeout per request phase, no connection reuse and
a second HTTP stack beside the one the services tests already use.

### 2. What crosses with a table (DR-0051)

- Columns come from `entry.schema["fields"]`, each `{"name", "type"}`, the same list that the
  OpenLineage schema facet takes (Decision 4), so one declaration feeds both. A type maps to
  OpenMetadata's `dataType` by the table `OPENMETADATA_DATA_TYPES` (`int`, `bigint`, `double`,
  `decimal`, `string`, `boolean`, `date`, `timestamp`); an entry without fields, or with a type that
  the table does not name, is refused before any request.
- Owners: `register_openmetadata_table` resolves `entry.asset.owner` to `{"id", "type"}` by name, a
  user first and a team second, and refuses a name that is neither; `build_openmetadata_table_request`
  takes the resolved references, so it stays pure and an offline caller passes none.
- Tags: each of `entry.asset.tags` is sent as a tag label with `tagFQN` as given, `labelType`
  `Manual`, `source` `Classification`, `state` `Confirmed`; region and environment are tags by
  convention (DR-0051, item 9). The kit creates no classification.
- Tier: the catalog entry's `metadata["tier"]`, which the `catalog_governance` example already sets
  and which a caller fills from the pipeline key `catalog.tier`, maps to a tier tag by
  `OPENMETADATA_TIER_TAGS`, which this Change owns as DR-0051 item 9 asks: `gold` to `Tier.Tier1`,
  `silver` to `Tier.Tier2`, `bronze` to `Tier.Tier3`. An unknown tier is refused; an entry without
  one sends none.
- Domain: the catalog entry's `metadata["domain"]`, sent in `domains` as a domain's qualified name,
  which must exist. The pipeline key `catalog.domain` joins the policy registry of `di-effect-data`
  beside `catalog.tier`, so that a pipeline declares it the same way.

### 3. DataHub leaves whole

Removed: the `datahub` extra and `catalog/datahub.py`; `INTEGRATION_DATAHUB` in the governance
registry; `ECOSYSTEM_PACKAGE_ACRYL_DATAHUB` and its catalog record in `di-effect-core`; the example
`datahub_integration` with its package, its README entry, the example index and catalog entries
(`examples/index.md`, `examples/example_catalog.py`) and its tests, among them
`test_datahub_integration_constants.py`. The `catalog_governance` example returns
`openmetadata_requests`, built with `build_openmetadata_table_request` from entries that gain typed
`fields` and keep their `tier`, in place of `datahub_payloads`, and the integration test of the
data-platform examples asserts on it. In the policy registry, the example of `schema.registry`
becomes `confluent`, because neither DataHub nor OpenMetadata is a schema registry. In
`platform/target_architecture.py` the OpenMetadata membrane's runtime output becomes
`openmetadata.create-table-request` and its proof obligations `request-matches-server-schema` and
`table-round-trip-proven`. The governance guide names DataHub's OpenLineage endpoint as a receiver
of the same events.

### 4. OpenLineage events with physical namespaces

- `openlineage_dataset(namespace, name, *, fields=None, facets=None)`: the namespace is required and
  the positional asset of today's signature leaves, which breaks a caller that passes a
  `DataAssetRef`. `openlineage_namespace(scheme, authority)` builds the documented forms
  (`postgres://host:port`, `mysql://host:port`, `s3://bucket`, `file`, `kafka://host:port`) and
  `dolphindb://host:port` for DolphinDB, which the naming page does not list.
- `openlineage_run_event` takes datasets built that way and loses `dataset_namespace`; `job_namespace`
  stays `di-effect` by default; `producer` becomes the URI
  `https://pypi.org/project/di-effect-governance/<version>/`.
- Facets: `jobType` (processing type `BATCH`, integration `DI_EFFECT`, job type `PIPELINE` or
  `STEP`), `schema` on a dataset with `fields`, `parent` when `parent_run_id`,
  `parent_job_namespace` and `parent_job_name` are given, `columnLineage` on an output when a mapping
  `{output field: [(namespace, name, field)]}` is given. `emit_openlineage_event` builds them as the
  client's facet classes, so each carries its `_producer` and `_schemaURL`. A job type outside
  `PIPELINE` and `STEP`, a processing type outside `BATCH` and `STREAMING`, and a field without a
  name are refused; a field without a type is sent without one.
- The event time is UTC with the `Z` designator. OpenMetadata 2.1.1 answers 400 "Invalid request
  format" to an event whose time ends in `+00:00`, which is the form Python's `isoformat` writes;
  two probes against the pinned server on 2026-11-30 found it, and the same event with `Z` became
  an edge with every facet of this decision.
- The run identifier is a UUID that the caller passes to the event and binds for the run with
  `di_effect_core.events.context.event_context(run_id=...)`; the observability plugin already copies
  that value to its spans as `di.run_id`. The telemetry service test (task 5.2) asserts that the
  spans and an event built for the same run carry one identifier.

### 5. The OpenTelemetry plugin

`_load_otel` imports `opentelemetry.trace` and `opentelemetry.metrics` before it reads them, and does
not cache a failure for the process. A span opens on one hook event and closes on another, so the
plugin cannot use the context manager `start_as_current_span`. Each plugin instance keeps its own
stack of open spans in a context variable, and starts each span with `start_span` under the newest
of them, or under the application's current span when it has none; a resolution inside another, and
a resolution or computation inside a scope, is then its child. The plugin does not change the global
context: the hooks call the plugins in one order on start and on end, so two instances that attached
and detached tokens would restore each other's context out of order, as the review found. A span
that an application's factory opens is therefore not a child of the resolution's span. The hook
context keys and the scope stack belong to the instance. `di-effect-core` emits `di.scope.enter`
once the scope has been entered, so that every enter event has its exit event; a scope whose entry
fails emits neither. The slow-dependency event is added before `span.end()`. Attributes whose value
is `None` are omitted. A unit test with the real
SDK (`InMemorySpanExporter`, `InMemoryMetricReader`) replaces the doubles' assertions on these four
points; the `test` group gains `di-effect-observability[otel]` for it, whose packages the lock
already holds.

### 6. Proof against the services

- `tools/openmetadata/docker-compose.openmetadata.yml`: the release compose of 2.1.1 without the
  ingestion service, `PIPELINE_SERVICE_CLIENT_ENABLED=false`, images pinned by digest, ports on
  `127.0.0.1`. Its tests live in `tests/services/openmetadata/`, which `SERVICE_TESTS` does not list,
  so that neither the default services run nor the DolphinDB profile of `tests/services/heavy/`
  starts it; `nox -s services -- tests/services/openmetadata` runs them under a host ticket.
- A session fixture starts the stack when a collected test lies in that directory, waits for
  `/api/v1/system/version`, logs in as the admin and takes the token of the seeded
  `ingestion-bot`, which holds `IngestionBotRole`, before it changes any policy. It then states the
  access configuration: it removes the view-all rule of `OrganizationPolicy` and the organization's
  default role `DataConsumer`, so that a person without a role is refused, as E14 found. The tests
  assert that the bot still writes a table and posts lineage after that.
- Tests: a table round trip (columns, owner, tag, tier, domain); a COMPLETE event with column lineage
  posted to `/api/v1/openlineage/lineage` with the client's HTTP transport, read back as an edge; a
  person without a role refused the table while the bot reads it.
- `tools/observability/docker-compose.collector.yml`: the core Collector, OTLP over HTTP, the `file`
  exporter writing to a directory that the fixture creates writable for the image's user. A test in
  `tests/services/telemetry/` resolves dependencies inside `event_context(run_id=...)`, exports spans
  and metrics through the OTLP HTTP exporter, reads the file, and checks that the spans carry the
  run identifier of an OpenLineage event built for the same run.
- The `services` dependency group gains `di-effect-governance[openmetadata]` and
  `opentelemetry-exporter-otlp-proto-http`, which the lock already holds through other packages.
- The Marquez stack, its fixture, its test, `INTEGRATION_MARQUEZ` and its registry test, and the
  Marquez lines of `tools/README.md` and `tools/lineage/README.md` leave once the OpenMetadata lineage
  test passes; `SERVICE_TESTS` loses `lineage` and gains `telemetry`.

## Who Relies On What Changes

- Code: `catalog/openmetadata.py`, `catalog/datahub.py` (removed), `lineage/openlineage.py`,
  `runtime/integrations/registry.py` and the manifest of `di-effect-governance`; the optional catalog
  of `di-effect-core`; the policy registry and `platform/target_architecture.py` (its membrane keeps
  its name, its output and obligations change) of `di-effect-data`; `plugins/opentelemetry.py` of
  `di-effect-observability`; the root manifest, the `services` group, `uv.lock` and `noxfile.py`; the
  Marquez integration and stack.
- Examples: `datahub_integration` (removed), `catalog_governance`, `_fundamental_pit` (its event
  names namespaces); the examples README, index and catalog.
- Tests: the unit tests of the two emitters, the OpenLineage builder, the plugin, the extras and the
  examples, the integration registry; the integration test of the data-platform examples; the
  services conftest and tests.
- Pages: the governance and observability guide, the overview, the ecosystem page, the governance
  package README, `tools/README.md` and `tools/lineage/README.md`, the changelog; the study's status
  line.

## Files Shared With Other Changes

- DR-0050: this Change turns its two links to `catalog/datahub.py` and `tools/lineage`, which it
  removes, into plain names and says which Change removed them; the record's text stays.
- `decision-record-amendments`: DR-0050 says that the DataHub stack leaves, and none exists; that
  record's amendment, not this Change, corrects the sentence.

## Risks / Trade-offs

- The OpenMetadata stack needs several GiB and minutes to start, so its tests stay in
  `tests/services/openmetadata/`, run by `nox -s services -- tests/services/openmetadata` under a host
  ticket, and out of the default services run and of the whole proof.
- No client-side validation: the request builder checks the required fields and the two tables; the
  server checks the rest, and the round trip test is the proof.
- The server matches an event's datasets to tables by name when no namespace mapping is configured;
  two tables of one name in different services would make that ambiguous, so the proof gives its
  tables names that occur once.
- Breaking for a user: the `datahub` extra and module, the SDK behind `openmetadata`, the emitter's
  functions, the positional asset of `openlineage_dataset`, `dataset_namespace` and the default
  namespaces of OpenLineage events.
- The independent review raised four points that stay as they are. The telemetry service test sets
  the SDK's global providers; it is the only test in its run that does, and the services session
  runs each invocation in a fresh process. The Compose stacks start with `up --wait`, which Compose
  5.8.1 accepts for the migration container that exits; the whole services run passed with it.
  `PRODUCER` reads the package's version when the module is imported, which needs the package to
  be installed, as every supported install is. A refusal of the user lookup other than 404 raises
  rather than falling through to the team lookup, because it is an error, not an absence.

## Migration Plan

A DataHub user points the OpenLineage client at DataHub's OpenLineage endpoint. An OpenMetadata user
creates the service, database and schema once, passes the schema's qualified name and a bot token,
and gives each catalog entry typed `fields`. A lineage caller passes a namespace for each dataset.

## Open Questions

None. Task 0.1 recorded the owner's agreement to the images; the trial of task 0.2 found release
2.1.1 as this design states.
