---
Status: stable
Date: 2026-04-14
---

# Ops Serving and Quality: Quality Dictionary

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-11.06 Data Dictionary and Quality Rules

### DDB-11.06.01 Field dictionary template

| Field | Type      | Description    | Rule ID     | Rule                     |
| ----- | --------- | -------------- | ----------- | ------------------------ |
| ts    | TIMESTAMP | event time     | Q-TS-001    | not null                 |
| sym   | SYMBOL    | instrument     | Q-SYM-001   | must exist in instrument |
| price | DOUBLE    | price          | Q-PRICE-001 | non-negative             |
| size  | INT       | quantity       | Q-SIZE-001  | positive                 |
| qty   | INT       | quantity       | Q-QTY-001   | positive                 |
| date  | DATE      | partition date | Q-DATE-001  | not null                 |
| var   | DOUBLE    | risk metric    | Q-VAR-001   | not null                 |

### DDB-11.06.02 Rule ID guidance

- Use rule IDs in domain dictionaries (per DDB-12.02 in
  [`monitoring-domain-dictionary.md`](monitoring-domain-dictionary.md)) and contracts (per
  DDB-11.05 in
  [`services-contracts-versioning.md`](services-contracts-versioning.md)).
- Extend rules with `Q-FIELD-NNN` identifiers per domain.