# 04 Performance and Cost: Maturity and Asset Partitioning

## 4.4 Capability Maturity Model

- L0: data available (ingest only).
- L1: structural standardization (schema/partition).
- L2: SLA control (latency/quality observable).
- L3: data productization (contracts/version/services).
- L4: automated governance (health + cost loops).

Triggers:

- L1 -> L2: hot path SLA met and replayable.
- L2 -> L3: contracts and gates enforced.
- L3 -> L4: quality/cost/lineage unified in governance dashboards.

## 4.5 Multi-Asset Partition and Field Differences

| Asset | Field extensions | Partitioning | PIT/semantics |
| --- | --- | --- | --- |
| Equity | sym, adj_factor, suspend_flag | date+sym | adjustments replayable |
| Futures | inst_id, expiry, roll_tag | date+inst_id | roll rules fixed |
| Options | opt_id, strike, call_put, expiry | date+opt_id | strike/expiry consistent |
| FX | ccy_pair, venue, quote_type | date+ccy_pair | session model per 6.3 trading sessions |
| Index | index_id, member_set, weight | date+index_id | constituent changes traceable |

Notes:

- Trading dates and timezones must follow `calendar`.
- Asset classes must share consistent symbol standards.
