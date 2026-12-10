# Design: Catalog And Lineage Acceptances

## Context

Two modules carry the capability. `catalog.openmetadata.build_openmetadata_table_request` turns a
`CatalogEntry` into the server's create-table request and `register_openmetadata_table` resolves the
owner, builds the request and PUTs it. `lineage.openlineage.openlineage_run_event` builds the run
event from datasets, jobs and facets, refusing a dataset without a namespace.

The unit tests cover the request shape, the tier mapping, the refusal and the event's facets. Two
service tests in `tests/services/openmetadata/` start a real server and prove the round trip and the
lineage edge; pytest ignores `tests/services`, no proof gate runs it, and `nox -s services` leaves
the directory out of its default paths, so it runs only as
`nox -s services -- tests/services/openmetadata`.

## Goals / Non-Goals

Goals: each scenario names a test that fails when its clause breaks, including the two clauses that
had no test.

Non-goals: changing the governance code or the service stack; collecting `tests/services` in a
default run.

## Decisions

### D1 — The two server scenarios name the service tests, and say where they run

`a table round trip` and `a lineage event becomes an edge in OpenMetadata` name the service tests
that start the server. Those tests are the only ones that can falsify a round trip and an edge; the
proof does not run them, nor does `nox -s services` unless the directory is named, and the design
records that rather than softening the scenarios. Each scenario names only its own test, so no
proof-borne test hides beside a services-only one.

### D2 — The refusal is proved to send nothing

`an entry the server cannot take is refused before the request` now names two tests: the existing
parametrized one, which builds the request and checks the error names the offending field, and a new
one that calls `register_openmetadata_table` with an entry that carries no owner — so the owner
lookup cannot run — against an `httpx.MockTransport` that records every request, and asserts the
`ValueError` and an empty record. It is parametrized over both refusals the scenario's GIVEN names,
an entry without columns and one with an unknown tier, so a register path that sent the table before
refusing either fails it.

The owner lookup precedes the build by design: a refused entry with an owner still GETs the owner
first. The new test uses entries without an owner, which is the case in which "send nothing" is
literally true; the lookup order is stated here so the acceptance is not read as more than it is.

### D3 — No ingestion dependency is read from the manifest and the imports

`the package carries no ingestion dependency` names a new test that reads
`packages/di-effect-governance/pyproject.toml`, normalizes every runtime dependency and every extra's
entries, and refuses `openmetadata-ingestion`; then parses every module under the package's `src`
with `ast` and refuses an import of `openmetadata_ingestion`, after asserting the scan found the
package's own modules, so an empty scan cannot pass. A runtime dependency, an extra's entry, an
`import` or a `from … import` of it fails the test. A dynamic import by string
(`importlib.import_module`) and an entry in a `[dependency-groups]` table of the package manifest
are not read; the package has neither today, and the scan names the static forms only. The existing `test_package_extras.py` already reads the same manifest for the
`all` aggregate, so the new test lives beside it.

### D4 — One run identifier across the two packages

`the event carries the run identifier its spans carry` names a new integration test. It opens an
`event_context(run_id=...)`, resolves a dependency with the OpenTelemetry plugin registered, reads
the run's identifier back from the event context, and builds the run event with it; then asserts the
event's `run.runId` and the span's `di.run_id` are that identifier. Each half is falsifiable on its
own: dropping `run_id` from the plugin's context attributes fails the span assertion, and a builder
that rewrote its `run_id` argument fails the event assertion.

What the test does not prove: the package never reads a span, so the identifier is joined by the
caller, and a caller that passed a different identifier would still be accepted. The clause states
the convention; this test pins both ends of it inside the proof. The Collector service test in
`tests/services/telemetry/` checks the same join against a real Collector outside the proof.

### D5 — Where the new tests live

The two unit tests join the modules whose subject they read (`test_openmetadata.py`,
`test_package_extras.py`). The cross-package test sits in
`tests/integration/di_effect_governance/`, beside the package whose event it builds.

## Risks / Trade-offs

- The manifest test restates the package's name as a string; renaming the distribution would not
  change the fact it checks, because the check is about the forbidden dependency's name, not the
  package's.
- The services scenarios remain unproven in the proof. Nothing here changes that.
- The run-identifier test depends on the telemetry plugin being importable in the same environment;
  the `test` group installs `di-effect-observability[otel]` already, which the telemetry acceptance
  relies on.

## Review

Filled in after the independent review, under `## 4. The review's findings` in `tasks.md`.
