# 11 Ops Serving and Quality: Quality Dictionary

## 11.6 Data Dictionary and Quality Rules

### 11.6.1 Field dictionary template

| Field | Type | Description | Rule ID | Rule |
| --- | --- | --- | --- | --- |
| ts | TIMESTAMP | event time | Q-TS-001 | not null |
| sym | SYMBOL | instrument | Q-SYM-001 | must exist in instrument |
| price | DOUBLE | price | Q-PRICE-001 | non-negative |
| size | INT | quantity | Q-SIZE-001 | positive |
| qty | INT | quantity | Q-QTY-001 | positive |
| date | DATE | partition date | Q-DATE-001 | not null |
| var | DOUBLE | risk metric | Q-VAR-001 | not null |

### 11.6.2 Rule ID guidance

- Use rule IDs in domain dictionaries (see 12.2) and contracts (see 11.5).
- Extend rules with `Q-FIELD-NNN` identifiers per domain.
