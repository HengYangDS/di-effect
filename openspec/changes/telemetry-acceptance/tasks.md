# Tasks

## 1. The tests that falsify each scenario

- [x] 1.1 Add `tests/integration/di_effect_observability/test_application_configured_sdk.py`: a
      process that builds the plugin before importing OpenTelemetry, then configures an in-memory
      exporter and resolves a nested dependency. Done when it asserts enabled, two resolution spans
      in one trace with the inner under the outer, and no empty attribute.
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

- [x] 2.1 Add an acceptance line to each of the three scenarios of `telemetry`. The slow scenario
      names its own test and the two that carry the requirement's other clauses; the Collector
      scenario names the in-process OTLP test and the Collector service test. Done when
      `openspec validate telemetry-acceptance --strict` passes.
- [x] 2.2 Add `telemetry` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Done when
      the two binding tests pass for it.

## 3. Verification

- [x] 3.1 Run the new and neighbouring tests: the unit OpenTelemetry module and
      `tests/integration/di_effect_observability/`. Done when all pass.
- [ ] 3.2 Break each test's subject and confirm the test fails, then restore: an eager tracer in
      place of the proxy, an empty attribute in place of a None one, a fast dependency in place of
      the slow one, and a receiver that answers without keeping the body. Done when each mutation
      fails exactly its own test.
- [ ] 3.3 Run the repository's own checks on the Change's files: `mise run fix`, Ruff, Prettier,
      markdownlint. Done when each reports no change.

## 4. The review's findings
