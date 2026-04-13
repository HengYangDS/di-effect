# Data Platform - PIT and CDC - PIT for A-Share Fundamentals (Three Statements)

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [PIT and CDC](../pit-cdc.md)
- **Back**: [PIT and CDC](../pit-cdc.md)

## Contents

- [Problem](#problem)
- [Data Model (Three Statements)](#data-model-three-statements)
- [PIT Window Definition](#pit-window-definition)
- [Join With Prices](#join-with-prices)
- [Implementation Evidence](#implementation-evidence)
- [PIT for Overwrite Snapshots (CDC + Zipper)](#pit-for-overwrite-snapshots-cdc--zipper)

______________________________________________________________________

## Problem

CDC-style PIT zipper tables are not always the real pain point for mid/low frequency quant research.
The dominant PIT challenge is **publish date** alignment between fundamentals and price bars:

- Fundamentals are overwritten upstream.
- Analysts backtest on trade dates, not ingestion timestamps.
- We need a stable "as-of" view for every trade date.

______________________________________________________________________

## Data Model (Three Statements)

Each table provides a report and announcement date:

- `income_statement(symbol, report_end, ann_date, net_income, ...)`
- `balance_sheet(symbol, report_end, ann_date, total_equity, ...)`
- `cashflow_statement(symbol, report_end, ann_date, operating_cashflow, ...)`

We build a **fundamentals view** keyed by:

```text
symbol + report_end + ann_date
```

______________________________________________________________________

## PIT Window Definition

For each symbol:

- `valid_from = ann_date`
- `valid_to = next_ann_date` (exclusive)
- last record has `valid_to = null`

This captures the "as-of" semantics used by research and backtests.

______________________________________________________________________

## Join With Prices

For each daily trade date:

```text
valid_from <= trade_date < valid_to
```

This produces a PIT-consistent factor dataset without CDC zipper mechanics.

______________________________________________________________________

## Implementation Evidence

See:

- [`examples/quant_scenarios/fundamental_pit.py`](../../../../examples/quant_scenarios/fundamental_pit.py)
- [`tests/integration/data_platform/test_data_platform_examples.py`](../../../../tests/integration/data_platform/test_data_platform_examples.py) (a-share fundamental PIT test)

______________________________________________________________________

## PIT for Overwrite Snapshots (CDC + Zipper)

For overwrite-style snapshots (daily bars, positions, holdings), PIT is built by:

- Capturing CDC events for each overwrite.
- Maintaining a zipper table with `valid_from_ts` / `valid_to_ts`.
- Querying with `valid_from_ts <= as_of < valid_to_ts` to avoid look-ahead.
- [`examples/quant_scenarios/daily_factor_pipeline.py`](../../../../examples/quant_scenarios/daily_factor_pipeline.py)
- [`docs/guides/data-platform/connectors/quant-daily-e2e.md`](../connectors/quant-daily-e2e.md)
