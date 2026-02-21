# CSV Options and Dialect Model

- **Doc ID**: DOC-DATA-046
- **Status**: Active
- **Owner**: Architecture Committee
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Section Goal**: Define a single SSOT for CSV read/write parameters across engines.

CSV options are normalized once and then mapped into stdlib `csv`, pandas, and polars.
This avoids per-engine drift and guarantees consistent behavior.

## 1. CSVOptions (SSOT)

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

## 2. Mapping to Engines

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

## 3. Financial Data Defaults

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

## 4. Example

```python
from di_effect_data.io_spec.files import file_source
from di_effect_data.pipeline.steps import extract_step

extract_step(
    name='extract_daily',
    source=file_source(
        path='/data/daily.csv',
        fmt='csv',
        params={
            'csv.quoting': 'none',
            'csv.escapechar': '\\',
            'csv.delimiter': ',',
        },
    ),
    outputs=('bars_daily',),
)
```

______________________________________________________________________

## 5. Version History

| Version | Date       | Notes                            |
| ------- | ---------- | -------------------------------- |
| 0.1     | 2026-02-05 | Initial CSVOptions SSOT baseline |
