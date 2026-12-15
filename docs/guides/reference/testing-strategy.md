---
subject: di-effect:guides:reference:testing-strategy
role: reference
state: active
relations:
  part_of: README.md
---

# Testing Strategy

How the test tree is layered, what a default run selects and what the suite writes.
[CONTRIBUTING.md](../../../CONTRIBUTING.md) states the test convention and the commands that run
the tests; the [command reference](runbook-registry.md) lists the Nox sessions.

Back: [Guides - Reference](README.md)

## Goals

- Keep core tests deterministic and fast on Python 3.14.
- Add property-based checks without skips in the Python-version matrix.
- Validate end-to-end data-platform scenarios that mirror A-share workflows.
- Make failures observable (reports and optional Allure results), not only red/green.

---

## Test Layers

1. **Unit tests (default):** pure functions, adapters, validation, policy. Always on.
1. **Property tests (opt-in):** generative invariants for pure logic (Hypothesis).
1. **Integration tests (default):** connectors and lightweight scenario smoke. The connector tests
   use stubs; with `DI_EFFECT_IT_REAL=1` they use the real client libraries.
1. **Service tests (opt-in):** tests against started Compose stacks, the end-to-end A-share flow
   among them. The pytest settings ignore `tests/services`; the `services` session names its
   directories and sets `DI_EFFECT_IT_REAL=1`, without which the suite deselects every test under
   a directory named `e2e`.

The suite derives the layer of a test from its path:

- `tests/unit/<component>/` -> `unit`
- `tests/integration/<component>/` -> `integration`
- `tests/services/e2e/` -> `e2e`
- `tests/property/<component>/` -> `property` (keeps component labels aligned to packages)

---

## Property-Based Tests (Hypothesis)

- Enabled only when `DI_EFFECT_PROPERTY_TESTS=1`; otherwise the suite deselects them.
- Python 3.14 is the only supported version, so nothing is skipped for a missing interpreter.
- Property tests must be deterministic: fixed settings, explicit assumptions, no time-based input.
- Do not import Hypothesis at module import time: the property tests import it inside the test
  function.
- The Hypothesis example database is `build/runtime/tool-cache/hypothesis` (override with
  `DI_EFFECT_HYPOTHESIS_DIR`).

---

## A-Share Scenario Coverage

Focus on quant mid/low frequency workflows:

- **Daily/Minute**: price bars, factors, backtest, live signal prep.
- **Fundamentals PIT**: three-statement tables with announcement dates.
- **Operational reality**: overwrite upstream, PIT via publish-date validity windows.

The goal is not a synthetic demo, but realistic research -> backtest -> live handoff.

---

## Reports

- The `tests-*` and `services` sessions write `junit.xml`, and the `tests-*` sessions
  `coverage.xml`, under `build/runtime/work/nox/<session>/`.
- With `DI_EFFECT_TEST_REPORT=1` a run also writes `summary.json` and `summary.md` under
  `build/runtime/work/pytest/reports/`. `DI_EFFECT_TEST_REPORT_DIR` changes the directory and
  `DI_EFFECT_TEST_REPORT_NAME` the base name; setting either one enables the summary.
- The summary holds the outcomes by layer, component and module, a classification audit (tests
  without a layer, component or module), and the Git branch, commit and dirty state when
  available.
- `allure-pytest` is part of the test dependencies. When Allure results are collected, a failed
  test attaches its traceback, stdout, stderr and captured log, truncated to keep reports lean.

---

## Test Utilities

- Factories live in [`tests/_factories.py`](../../../tests/_factories.py) for `RunContext`,
  `AdapterContext`, `StepSpec`, and `PipelineSpec`.
- Snapshots live in `tests/snapshots/` and are managed by
  [`tests/_snapshots.py`](../../../tests/_snapshots.py).
- Set `DI_EFFECT_SNAPSHOT_UPDATE=1` to update snapshots (override root with
  `DI_EFFECT_SNAPSHOT_DIR`).

---

## Allure Report Structure

- **Epic/Feature/Story (Behaviors view)**: default mapping is layer -> epic; component -> feature
  (or module when no component); module -> story when component exists. Explicit `@epic` /
  `@feature` / `@story` labels take precedence.
- **Parent suite**: test layer (`Unit`, `Integration`, `E2E`, `Property`).
- **Suite**: component folder (ex: `di_effect_core`) or module when no component folder.
- **Sub-suite**: module name (with `test_` prefix stripped).
- **Labels**: `layer`, `component`, `module`, plus `requires_env` / `requires_optional` (CSV list)
  when gated.
- **Tags**: `unit`, `integration`, `e2e`, `property`, `slow`, `requires_env`, `requires_optional`.

---

## Zero-Skip Rule

The default matrix run must be green with **zero skips**. Opt-in suites are deselected (not skipped)
unless explicitly enabled. Use `@pytest.mark.requires_env(...)` /
`@pytest.mark.requires_optional(...)` to deselect gated tests: the suite deselects a test whose
named environment variables are unset or whose named modules cannot be imported.

---

## Matrix and Coverage

- The session `tests-3.14` runs the test tree on the supported interpreter. A missing interpreter
  fails the session.
- The `coverage` session combines their data and judges statements and branches over every package
  source against one floor of 95 percent
  ([coverage settings](../../../.config/checks/coverage/coverage.toml)).

---

## Tests vs Examples (Boundary)

- **Examples** are runnable narratives for users (low boilerplate, high clarity).
- **Tests** are verification artifacts (assertions, invariants, regression safety).
- Examples must never be the only place a behavior is validated.
- Tests should not double as usage docs; examples should not hide failure cases.
