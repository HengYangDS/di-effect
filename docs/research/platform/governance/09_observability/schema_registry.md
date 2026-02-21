# 09 Observability and Contracts: Schema Registry

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-09.02 Schema Registry and Contract Validation

Flow:

1. Submit `schema.json` and contract change notes.
1. Auto-check backward/forward compatibility.
1. Generate `schema.version` and register.
1. Pre-release contract diff and sample query checks.

Contract example (JSON):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.1.0"},
  "fields": ["ts", "sym", "open", "high", "low", "close", "volume"],
  "compatibility": "backward"
}
```

Notes:

- Incompatible changes must bump `schema.version` major.
- Contract validation failure blocks release.
