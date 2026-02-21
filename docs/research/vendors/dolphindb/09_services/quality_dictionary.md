# 11 Ops Serving and Quality: Quality Dictionary

- **Last Updated**: 2026-02-20

______________________________________________________________________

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

- Use rule IDs in domain dictionaries (per DDB-12.02 in `docs/research/vendors/dolphindb/sections/12_domain_dictionary.md`) and contracts (per DDB-11.05 in `docs/research/vendors/dolphindb/sections/11_contracts_and_versioning.md`).
- Extend rules with `Q-FIELD-NNN` identifiers per domain.
