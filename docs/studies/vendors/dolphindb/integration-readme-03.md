# DolphinDB Integration

- **Category**: 03 - Integration & Architecture
- **Purpose**: Technical integration patterns and architecture guidelines
- **Audience**: Architects, senior engineers
- **Last Updated**: 2026-02-20

______________________________________________________________________

## Documents

| Document                                                                   | Description                                 | Read Time |
| -------------------------------------------------------------------------- | ------------------------------------------- | --------- |
| [integration-architecture.md](integration-architecture.md)                 | System architecture overview                | 20 min    |
| [integration-ecosystem.md](integration-ecosystem.md)                       | Ecosystem integrations and plugins          | 15 min    |
| [integration-data-models.md](integration-data-models.md)                   | Data modeling and partitioning strategies   | 20 min    |
| [integration-decision-matrices.md](integration-decision-matrices.md)       | Technical decision frameworks               | 15 min    |
| [integration-performance-security.md](integration-performance-security.md) | Performance and security patterns           | 20 min    |
| [integration-roadmap-acceptance.md](integration-roadmap-acceptance.md)     | Integration roadmap and acceptance criteria | 15 min    |
| [integration-streaming-patterns.md](integration-streaming-patterns.md)     | Streaming integration patterns              | 20 min    |
| [integration-integration-map.md](integration-integration-map.md)           | Complete integration topology               | 15 min    |

______________________________________________________________________

## Integration Patterns

### Data Ingestion

- Batch ingestion (CSV, Parquet)
- Streaming ingestion (Kafka, custom)
- CDC integration (MySQL binlog)

### Query Patterns

- Time-series queries (OHLCV, tick data)
- Point-in-time queries (asof join)
- Aggregations and analytics

### Export Patterns

- Parquet export for ML
- CSV export for reporting
- API serving for applications

______________________________________________________________________

## Related Sections

- **Fit Assessment**: [Fit Assessment](fit-assessment-readme.md)
- **POC Planning**: [POC Planning](poc-planning-readme.md)
- **Phase Execution**: [Phase Execution](phase-execution-readme.md)

**Navigation**:

- [architecture](integration-architecture.md)
- [data_models](integration-data-models.md)
- [decision_matrices](integration-decision-matrices.md)
- [ecosystem](integration-ecosystem.md)
- [integration_map](integration-integration-map.md)
- [performance_security](integration-performance-security.md)
- [roadmap_acceptance](integration-roadmap-acceptance.md)
- [streaming_patterns](integration-streaming-patterns.md)
