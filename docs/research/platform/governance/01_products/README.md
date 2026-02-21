# Data Products Standards

- **Category**: 01 - Data Products

- **Purpose**: Define standards for data product development and management

- **Audience**: Data engineers, product managers

- **Last Updated**: 2026-02-20

## Documents

| Document                                   | Description                                  | Read Time |
| ------------------------------------------ | -------------------------------------------- | --------- |
| [hot_path.md](hot_path.md)                 | Hot path (real-time/near-real-time) products | 15 min    |
| [batch.md](batch.md)                       | Batch processing products                    | 15 min    |
| [consumer_mapping.md](consumer_mapping.md) | Consumer/producer mapping standards          | 10 min    |
| [pit_semantics.md](pit_semantics.md)       | Point-in-time semantics for data products    | 20 min    |
| [e2e_example.md](e2e_example.md)           | End-to-end data product example              | 25 min    |
| [data_map_entity.md](data_map_entity.md)   | Data map entity standards                    | 15 min    |

______________________________________________________________________

## Product Types

### Hot Path Products

- Real-time market data feeds
- Streaming analytics
- Low-latency serving
- **SLA**: < 100ms P99 latency

### Batch Products

- Daily factor calculations
- Historical data marts
- Overnight reconciliation
- **SLA**: Complete before market open

### Hybrid Products

- CDC-based incremental updates
- Near-real-time aggregations
- Mixed hot/cold data access

______________________________________________________________________

## Standards Checklist

### All Products Must Have

- ✅ Data contract (schema + SLA)
- ✅ Ownership assignment (team + oncall)
- ✅ Quality gates (validation rules)
- ✅ Monitoring dashboards
- ✅ Runbook documentation

### Hot Path Products Must Also Have

- ✅ Latency SLA (P95/P99)
- ✅ Freshness SLA (max lag)
- ✅ Backpressure handling
- ✅ Degradation strategy

### Batch Products Must Also Have

- ✅ Completion SLA (time window)
- ✅ Retry policy
- ✅ Reconciliation strategy
- ✅ Backfill procedures

______________________________________________________________________

## Related Sections

- **Quality**: [02. Quality](../02_quality/README.md) - Quality gates and lineage
- **Operations**: [03. Operations](../03_operations/README.md) - Runbooks and health monitoring
- **Release**: [04. Release](../04_release/README.md) - Release management

**Navigation**:

- [batch](batch.md)
- [consumer_mapping](consumer_mapping.md)
- [data_map_entity](data_map_entity.md)
- [e2e_example](e2e_example.md)
- [hot_path](hot_path.md)
- [pit_semantics](pit_semantics.md)
