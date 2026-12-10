# Proposal: Bind Catalog And Lineage To The Server And The Run They Name

## Why

`catalog-lineage` states four requirements and six scenarios, and no scenario named a test. The
behaviour lives in `di_effect_governance.catalog.openmetadata` and
`di_effect_governance.lineage.openlineage`, tested by units that build requests in memory and by two
service tests that start a real OpenMetadata 2.1.1 server.

Two clauses had no test at all. The requirement says the package MUST NOT depend on
`openmetadata-ingestion`; nothing read the manifest or the imports to check it, so adding the
dependency would have gone unnoticed. And the
requirement says a run event's identifier MUST be the one its spans carry as `di.run_id`; the only
test that compared the two is the Collector service test in `tests/services/telemetry/`, which the
proof does not run. The new test brings that comparison into the proof. It pins the convention the
package documents; it does not make the package derive the identifier from a span, so a caller that
passes a different identifier is still accepted, as before.

The refusal scenario also stopped short: its test built the request directly, so "and send nothing"
was never exercised — a register path that sent the table before refusing would have passed.

## What Changes

- Two scenarios are added where a requirement states a clause no scenario carried: the package
  carries no ingestion dependency, and the event carries the run identifier its spans carry.
- Three tests are added: a refused entry sends nothing, for both refusals the scenario names (a
  recording client sees no request); the package's manifest, extras and parsed imports name no
  `openmetadata-ingestion`; and a run's event and its spans carry one identifier across
  `di-effect-governance` and `di-effect-observability`. The tier test now builds the scenario's own
  entry, `silver` with the domain `Finance`.
- Every scenario names the tests that falsify it. The two server scenarios name the service tests,
  which run only when named, as `nox -s services -- tests/services/openmetadata`; the session's
  default paths leave them out, and the design records that the proof does not run them.
- `tests/unit/repository/test_spec_acceptance.py` adds `catalog-lineage` to `BOUND`.

Out of scope: changing the governance code, the OpenMetadata client, the request mapping, or the
service stack.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `catalog-lineage`: six scenarios gain acceptance lines and two are added; the requirements' text
  does not change.

## Impact

- Tests: three new tests in `tests/unit/di_effect_governance/`, one strengthened, one new module in
  `tests/integration/di_effect_governance/`, and one line in `test_spec_acceptance.py`.
- No product code changes, no dependency changes.
