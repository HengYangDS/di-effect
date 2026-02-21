# 04 Performance and Cost: Maturity and Asset Partitioning

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-04.04 Capability Maturity Model

- L0: data available (ingest only).
- L1: structural standardization (schema/partition).
- L2: SLA control (latency/quality observable).
- L3: data productization (contracts/version/services).
- L4: automated governance (health + cost loops).

Triggers:

- L1 to L2: hot path SLA met and replayable.
- L2 to L3: contracts and gates enforced.
- L3 to L4: quality/cost/lineage unified in governance dashboards.

______________________________________________________________________

## GOV-04.05 Multi-Asset Partition and Field Differences

| Asset   | Field extensions                 | Partitioning  | PIT/semantics                                                                                                       |
| ------- | -------------------------------- | ------------- | ------------------------------------------------------------------------------------------------------------------- |
| Equity  | sym, adj_factor, suspend_flag    | date+sym      | adjustments replayable                                                                                              |
| Futures | inst_id, expiry, roll_tag        | date+inst_id  | roll rules fixed                                                                                                    |
| Options | opt_id, strike, call_put, expiry | date+opt_id   | strike/expiry consistent                                                                                            |
| FX      | ccy_pair, venue, quote_type      | date+ccy_pair | session model per GOV-06.03 in `docs/research/platform/governance/sections/06_trading_sessions.md` trading sessions |
| Index   | index_id, member_set, weight     | date+index_id | constituent changes traceable                                                                                       |

Notes:

- Trading dates and timezones must follow `calendar`.
- Asset classes must share consistent symbol standards.
