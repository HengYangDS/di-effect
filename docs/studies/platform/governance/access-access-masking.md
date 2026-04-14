---
Status: stable
Date: 2026-04-14
---

# Access and Standards: Access and Masking

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-02.01 Field-Level Access and Masking Template

| role          | allow_fields        | mask_fields   | notes                         |
| ------------- | ------------------- | ------------- | ----------------------------- |
| role:research | \*                  | -             | internal research full access |
| role:trading  | ts,sym,price,volume | -             | trading read-only             |
| role:external | ts,sym,close        | close:round_2 | external access               |

Policy example (JSON):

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

- Masking should be enforced at view or API layers.
- Audit must record user, time, fields, and policy version.