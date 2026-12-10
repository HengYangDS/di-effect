# Tasks

## 1. The tests that falsify each scenario

- [x] 1.1 Add `tests/integration/di_effect_observability/test_application_configured_sdk.py`: a
      process that builds the plugin before `opentelemetry.trace` is in `sys.modules`, then
      configures an in-memory exporter and resolves a nested dependency. Done when it asserts
      enabled, two resolution spans in one trace with the inner under the outer, and no empty
      attribute on a bare span (a resolution with no run and no graph version in its context).
- [x] 1.2 Add `tests/integration/di_effect_observability/test_otlp_export.py`: a process that starts
      an OTLP receiver over HTTP, exports one run to it, and keeps every body. Done when the test
      decodes the traces and metrics and finds the `di.resolve.*` spans with `di.run_id` and the
      plugin's metric names.
- [x] 1.3 Add `test_a_slow_resolution_through_the_injector_keeps_its_event` to
      `tests/unit/di_effect_observability/test_opentelemetry.py`. Done when a dependency that takes
      longer than the fixture's threshold is resolved and its span holds `slow_dependency`.
- [x] 1.4 Add `opentelemetry-exporter-otlp-proto-http>=1.45.2` to the `test` dependency group and
      `uv lock`. Done when `uv.lock` names it under the `test` group and `uv sync --frozen` installs
      it.

## 2. The binding

- [x] 2.1 Add an acceptance line to each of the five scenarios of `telemetry` (three scenarios after
      splitting the requirement's clauses, plus the two for the OTLP receiver and the Collector).
      Each scenario names exactly one test; no proof-borne test is grouped with a services-only
      test. Done when `openspec validate telemetry-acceptance --strict` passes.
- [x] 2.2 Add `telemetry` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Done when
      the two binding tests pass for it.

## 3. Verification

- [x] 3.1 Run the new and neighbouring tests: the unit OpenTelemetry module and
      `tests/integration/di_effect_observability/`. Done when all pass.
- [x] 3.2 Break each test's subject and confirm its test fails, then restore: an eager no-op tracer
      (SDK-scenario test); `_present` returned `None`-valued attributes (SDK-scenario test); a fast
      dependency (slow-event test); receiver writes empty bodies (OTLP test). Done when each
      mutation fails exactly its named test.
- [x] 3.3 Run the repository's own checks on the Change's files: `mise run fix`, Ruff,
      markdownlint, Prettier. Done when each reports no change.

## 4. The review's findings

An independent review read the whole Change before the archive: nine findings, two blocking.

- 1 (blocking) The empty-attribute clause could not fail in the SDK test: the run always supplied
  all attributes, and `_present`'s omission was never exercised. Answered: the application now runs
  a bare resolution (no run, no graph version) with its own plugin instance, and the test reads
  `report["bare_spans"]` for the empty-attribute check.
- 2 (blocking) The Collector scenario named a services-only test alongside the in-process OTLP
  test, mixing proof-borne and non-proof-borne tests in one acceptance line. Answered: the
  requirement gains three scenarios (slow event, attribute omission, run-id) and the Collector
  scenario is split into two: one for the in-process OTLP receiver (proof-borne), one for the real
  Collector (services only), each naming exactly one test.
- 3 (advisory) The slow-scenario acceptance named two tests for clauses its own WHEN/THEN never
  stated. Answered: the slow scenario names only the slow test; the other two clauses have their
  own scenarios.
- 4 (advisory) D1 described the application as never importing OpenTelemetry; it does import it,
  just after building the plugin. Answered: D1 now says the plugin is built before
  `opentelemetry.trace` is in `sys.modules`.
- 5 (advisory) D4 and proposal Impact understated the transitive cost. Answered: D4 now names the
  actual packages added.
- 6 (advisory) Task 3.2 said "each mutation fails exactly its own test", which was not reachable.
  Answered: 3.2 names the concrete mutation per subject.
- 7–9 (advisory) OTLP receiver concurrency note, duplicate pin, and design prose with execution
  history. Not changed: the receiver's sequential span path makes the collision impossible in
  practice; the duplicate pin is kept because services syncs both groups; the RISKS bullet is
  removed per the finding.
