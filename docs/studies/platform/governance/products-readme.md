# Data Products Standards

- **Category**: 01 - Data Products
- **Purpose**: Define standards for data product development and management
- **Audience**: Data engineers, product managers
- **Last Updated**: 2026-02-20

______________________________________________________________________

## Documents

| Document                                                     | Description                                  | Read Time |
| ------------------------------------------------------------ | -------------------------------------------- | --------- |
| [products-hot-path.md](products-hot-path.md)                 | Hot path (real-time/near-real-time) products | 15 min    |
| [products-batch.md](products-batch.md)                       | Batch processing products                    | 15 min    |
| [products-consumer-mapping.md](products-consumer-mapping.md) | Consumer/producer mapping standards          | 10 min    |
| [products-pit-semantics.md](products-pit-semantics.md)       | Point-in-time semantics for data products    | 20 min    |
| [products-e2e-example.md](products-e2e-example.md)           | End-to-end data product example              | 25 min    |
| [products-data-map-entity.md](products-data-map-entity.md)   | Data map entity standards                    | 15 min    |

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

- **Quality**: [Quality](quality-readme.md) - Quality gates and lineage
- **Operations**: [Operations](operations-readme.md) - Runbooks and health monitoring
- **Release**: [Release](release-readme.md) - Release management

**Navigation**:

- [batch](products-batch.md)
- [consumer_mapping](products-consumer-mapping.md)
- [data_map_entity](products-data-map-entity.md)
- [e2e_example](products-e2e-example.md)
- [hot_path](products-hot-path.md)
- [pit_semantics](products-pit-semantics.md)
