# Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant Scenario

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-12
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu ->
  Yong)

---

## Contents

- [Why this scenario](#why-this-scenario)
- [Example Coverage](#example-coverage)
- [Pipeline Outline (Daily + Fundamentals PIT)](#pipeline-outline-daily--fundamentals-pit)
- [Evidence](#evidence)

---

## Why this scenario

Target audience is a large internal quant platform (A-share, mid/low frequency). We prioritize:

- Daily/minute bars as the primary research surface.
- Fundamental three-statement data with publish dates (PIT).
- Research -> backtest -> live order handoff in one pipeline.

---

## Example Coverage

- Daily + fundamentals PIT + factor + backtest + orders:
  - `examples/quant_scenarios/fundamental_pit.py`
- Minute bar intraday features:
  - `examples/quant_scenarios/minute_bars.py`
- Optional tick/snapshot microstructure:
  - `examples/quant_scenarios/tick_snapshot.py`

These are not abstract demos; they emulate a realistic A-share workflow.

---

## Pipeline Outline (Daily + Fundamentals PIT)

01. Extract daily bars from RDBMS (MySQL-style).
02. Extract income/balance/cashflow tables.
03. Merge statements into a unified fundamentals view.
04. Build PIT validity windows by announcement date.
05. Compute daily factors using PIT lookup.
06. Run quality checks (row count + schema + drift).
07. Backtest (simple top-1 signal).
08. Emit orders for execution handoff.
09. Persist factors and orders (CSV + DolphinDB sink).
10. Emit governance artifacts (data map + catalog + audit).

---

## Evidence

The smoke test `tests/integration/data_platform/test_data_platform_examples.py` validates:

- PIT rows and factor rows exist.
- Backtest and order artifacts are produced.
- Mermaid graph shows the intended edges.
- Quality reports are OK for prices and factors.
- Data map / OpenLineage payloads are generated.
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.
