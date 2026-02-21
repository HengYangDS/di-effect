# DolphinDB Integration

- **Category**: 03 - Integration & Architecture

- **Purpose**: Technical integration patterns and architecture guidelines

- **Audience**: Architects, senior engineers

- **Last Updated**: 2026-02-20

## Documents

| Document                                           | Description                                 | Read Time |
| -------------------------------------------------- | ------------------------------------------- | --------- |
| [architecture.md](architecture.md)                 | System architecture overview                | 20 min    |
| [ecosystem.md](ecosystem.md)                       | Ecosystem integrations and plugins          | 15 min    |
| [data_models.md](data_models.md)                   | Data modeling and partitioning strategies   | 20 min    |
| [decision_matrices.md](decision_matrices.md)       | Technical decision frameworks               | 15 min    |
| [performance_security.md](performance_security.md) | Performance and security patterns           | 20 min    |
| [roadmap_acceptance.md](roadmap_acceptance.md)     | Integration roadmap and acceptance criteria | 15 min    |
| [streaming_patterns.md](streaming_patterns.md)     | Streaming integration patterns              | 20 min    |
| [integration_map.md](integration_map.md)           | Complete integration topology               | 15 min    |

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

- **Fit Assessment**: [01. Fit Assessment](../01_fit_assessment/README.md)
- **POC Planning**: [02. POC Planning](../02_poc_planning/README.md)
- **Phase Execution**: [04. Phase Execution](../04_phase_execution/README.md)

**Navigation**:

- [architecture](architecture.md)
- [data_models](data_models.md)
- [decision_matrices](decision_matrices.md)
- [ecosystem](ecosystem.md)
- [integration_map](integration_map.md)
- [performance_security](performance_security.md)
- [roadmap_acceptance](roadmap_acceptance.md)
- [streaming_patterns](streaming_patterns.md)
