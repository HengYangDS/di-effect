# 15 Downstream and Exchange

## 15.1 Visualization and Downstream Consumption

- Grafana data sources for monitoring and business dashboards.
- BI tools access read-only views via JDBC/ODBC.
- Downstream systems prefer serving tables.

## 15.2 Export and Exchange Formats

- Parquet/Arrow/HDF5 as primary interchange formats.
- Historical archives exported in batch to object storage.

## 15.3 Training Data Construction

- Feature tables as the canonical training data surface.
- AI DataLoader as the training data entry point.
- Training and backtests use the same data sources.

## 15.4 Scale-Out and Resource Strategy

- Rebalance data after scale-out.
- New nodes take hot partitions first.
- Keep streaming priority during peak periods.

## 15.5 Governance Templates (Migrated)

- This file keeps DolphinDB-specific evaluation only.
- Platform governance templates moved to [platform/governance/README.md](../../../platform/governance/README.md).
- Governance docs keep original numbering for traceability.
