# Appendix T: CSV Params (File/Object Store)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Make CSV read/write behavior explicit and consistent across file and object store
> connectors.

Key takeaways:

- Defaults are `csv.quoting=none` and `csv.escapechar=\` (handles embedded commas without quoting).
- Use `source.params` / `sink.params` to override CSV behavior for file/ftp/s3/oss connectors.
- For quoted CSV sources, set `csv.quoting=minimal` and `csv.quotechar="`.

Common params:

| Key                    | Type | Default | Notes                                  |
| ---------------------- | ---- | ------- | -------------------------------------- |
| `csv.quoting`          | enum | `none`  | `none`, `minimal`, `all`, `nonnumeric` |
| `csv.escapechar`       | str  | `\`     | Required when quoting is none          |
| `csv.delimiter`        | str  | `,`     | Single-character delimiter             |
| `csv.quotechar`        | str  | `"`     | Single-character quote marker          |
| `csv.doublequote`      | bool | `true`  | Only used when quoting is enabled      |
| `csv.skipinitialspace` | bool | `false` | Skip spaces after delimiter            |
| `csv.strict`           | bool | `false` | Reader strict mode                     |
| `csv.lineterminator`   | str  | `\n`    | Writer line terminator                 |
| `csv.extrasaction`     | enum | `raise` | Writer behavior for extra keys         |
| `csv.restval`          | any  | `''`    | Writer fill value for missing keys     |
| `csv.fieldnames`       | list | auto    | Provide explicit field order           |

Notes:

- `csv.fieldnames` overrides header inference; when provided and rows are empty, the header is still
  emitted.
- If the source CSV uses quoting, set `csv.quoting` and `csv.quotechar` accordingly and omit
  `csv.escapechar` unless required.

---
