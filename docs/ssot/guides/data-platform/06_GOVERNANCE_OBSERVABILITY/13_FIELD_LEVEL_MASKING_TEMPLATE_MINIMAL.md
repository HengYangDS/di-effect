# Field-Level Masking Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Define field-level redaction without exposing raw tables.

Key takeaways:

- Apply masking at view/API layers.
- Audit field-level access and policy versions.

| Role            | allow_fields          | mask_fields     | Notes             |
| --------------- | --------------------- | --------------- | ----------------- |
| `role:research` | `*`                   | -               | internal research |
| `role:trading`  | `ts,sym,price,volume` | -               | read-only         |
| `role:external` | `ts,sym,close`        | `close:round_2` | external access   |

Example policy (minimal):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "rules": [
    {"role": "role:research", "allow": ["*"], "mask": []},
    {"role": "role:external", "allow": ["ts", "sym", "close"], "mask": ["close:round_2"]}
  ]
}
```

Notes:

- Masking policies are stored in governance services, not in pipeline metadata.
- Audit must record `principal`, `dataset_id`, `fields`, and policy version.
