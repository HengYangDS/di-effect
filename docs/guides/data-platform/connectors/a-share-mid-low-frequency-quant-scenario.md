# Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant Scenario

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Why this scenario](#why-this-scenario)
- [Example Coverage](#example-coverage)
- [Pipeline Outline (Daily + Fundamentals PIT)](#pipeline-outline-daily--fundamentals-pit)
- [Evidence](#evidence)

______________________________________________________________________

## Why this scenario

Target audience is a large internal quant platform (A-share, mid/low frequency). We prioritize:

- Daily/minute bars as the primary research surface.
- Fundamental three-statement data with publish dates (PIT).
- Research -> backtest -> live order handoff in one pipeline.

______________________________________________________________________

## Example Coverage

- Daily + fundamentals PIT + factor + backtest + orders:

  - [`examples/quant_scenarios/fundamental_pit.py`](../../../../examples/quant_scenarios/fundamental_pit.py)

- Minute bar intraday features:

  - [`examples/quant_scenarios/minute_bars.py`](../../../../examples/quant_scenarios/minute_bars.py)

- Optional tick/snapshot microstructure:

  - [`examples/quant_scenarios/tick_snapshot.py`](../../../../examples/quant_scenarios/tick_snapshot.py)

These are not abstract demos; they emulate a realistic A-share workflow.

______________________________________________________________________

## Pipeline Outline (Daily + Fundamentals PIT)

1. Extract daily bars from RDBMS (MySQL-style).
1. Extract income/balance/cashflow tables.
1. Merge statements into a unified fundamentals view.
1. Build PIT validity windows by announcement date.
1. Compute daily factors using PIT lookup.
1. Run quality checks (row count + schema + drift).
1. Backtest (simple top-1 signal).
1. Emit orders for execution handoff.
1. Persist factors and orders (CSV + DolphinDB sink).
1. Emit governance artifacts (data map + catalog + audit).

______________________________________________________________________

## Evidence

The smoke test [`tests/integration/data_platform/test_data_platform_examples.py`](../../../../tests/integration/data_platform/test_data_platform_examples.py) validates:

- PIT rows and factor rows exist.
- Backtest and order artifacts are produced.
- Mermaid graph shows the intended edges.
- Quality reports are OK for prices and factors.
- Data map / OpenLineage payloads are generated.
- When DolphinDB is enabled, include `plugin_inventory.json` and `connector_versions.json`.

______________________________________________________________________

## CSV Options and Dialect Model

- **Doc ID**: DOC-DATA-046
- **Status**: Active
- **Owner**: Architecture Committee
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../README.md#data-platform---overview)

> **Section Goal**: Define a single SSOT for CSV read/write parameters across engines.

CSV options are normalized once and then mapped into stdlib `csv`, pandas, and polars. This avoids
per-engine drift and guarantees consistent behavior.

______________________________________________________________________

## CSVOptions (SSOT)

> **Section Goal**: Provide a stable, engine-neutral schema.

| Field              | Default | Purpose              | Notes                       |
| ------------------ | ------- | -------------------- | --------------------------- |
| `delimiter`        | `,`     | Column separator     | Single char                 |
| `quotechar`        | `"`     | String quote         | Single char                 |
| `escapechar`       | `\\`    | Escape char          | Single char                 |
| `quoting`          | `none`  | Quoting mode         | none/minimal/all/nonnumeric |
| `doublequote`      | `true`  | Quote escaping       | stdlib csv                  |
| `skipinitialspace` | `false` | Trim after delimiter | stdlib csv                  |
| `lineterminator`   | `\n`    | Line break           | LF only                     |
| `strict`           | `false` | Strict parse         | stdlib csv                  |
| `fieldnames`       | `null`  | Fixed headers        | Optional                    |
| `extrasaction`     | `raise` | Extra keys policy    | stdlib writer only          |
| `restval`          | `''`    | Fill missing values  | stdlib writer only          |

Rules:

- `delimiter`/`quotechar`/`escapechar` are single characters.
- When `quoting=none`, `escapechar` is required.
- Defaults are safe for embedded commas and deterministic output.

______________________________________________________________________

## Mapping to Engines

> **Section Goal**: Preserve behavior across stdlib, pandas, and polars.

| CSVOptions         | stdlib `csv`       | pandas             | polars            |
| ------------------ | ------------------ | ------------------ | ----------------- |
| `delimiter`        | `delimiter`        | `sep`              | `separator`       |
| `quotechar`        | `quotechar`        | `quotechar`        | `quote_char`      |
| `escapechar`       | `escapechar`       | `escapechar`       | `escape_char`     |
| `quoting`          | `quoting`          | `quoting`          | `quoting`         |
| `doublequote`      | `doublequote`      | `doublequote`      | `double_quote`    |
| `skipinitialspace` | `skipinitialspace` | `skipinitialspace` | N/A               |
| `lineterminator`   | `lineterminator`   | `lineterminator`   | `line_terminator` |
| `strict`           | `strict`           | N/A                | N/A               |

Notes:

- Some engines do not support `strict`, `extrasaction`, or `restval`; preserve them in metadata.
- Use adapter-specific fallbacks when a field is unsupported.

______________________________________________________________________

## Financial Data Defaults

> **Section Goal**: Provide sane defaults for quant workflows.

Recommended defaults:

- `quoting=none`
- `escapechar=\\`
- `lineterminator=\n`
- `delimiter=,`

Rationale:

- Deterministic output for hash-based pipelines.
- Safely handles embedded commas in text fields.
- Compatible with high-volume minute bars and day bars.

______________________________________________________________________

## Example

```python
from di_effect_data.io_spec.files import file_source
from di_effect_data.pipeline.steps import extract_step

extract_step(
    name="extract_daily",
    source=file_source(
        path="var/data/examples/daily.csv",
        fmt="csv",
        params={
            "csv.quoting": "none",
            "csv.escapechar": "\\",
            "csv.delimiter": ",",
        },
    ),
    outputs=("bars_daily",),
)
```

______________________________________________________________________

## Version History

| Version | Date       | Notes                            |
| ------- | ---------- | -------------------------------- |
| 0.1     | 2026-02-05 | Initial CSVOptions SSOT baseline |
