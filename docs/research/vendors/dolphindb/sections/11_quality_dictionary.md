# 11 Ops Serving and Quality: Quality Dictionary

## 11.6 Data Dictionary and Quality Rules

### Field dictionary template

| Field | Type | Description | Rule |
| --- | --- | --- | --- |
| ts | TIMESTAMP | event time | not null |
| sym | SYMBOL | instrument | must exist in instrument |
| price | DOUBLE | price | >= 0 |
| size | INT | quantity | > 0 |

### Quality rule examples

- ts is non-null and monotonic.
- sym exists in instrument.
- price >= 0.
- size > 0.
