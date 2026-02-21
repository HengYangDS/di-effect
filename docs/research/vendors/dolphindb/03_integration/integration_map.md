# 17 Closeout Summary: Integration Map

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-17.01 External System Integration Map

Goal: define the boundary of DolphinDB integrations within the quant platform.

Typical integrations:

- Messaging and MQ plugins: Kafka, MQTT, ZeroMQ for stream tables and subscriptions.
- Object storage and formats: AWS plus Parquet or Arrow for archive and interchange.
- SDKs and connectors: Python, Java, JDBC, ODBC, REST, and Web API for research and downstream delivery.
- Visualization and monitoring: Grafana data source for dashboards and alerting.
- Training systems: AI DataLoader for model and factor training pipelines.

Principles:

- Inputs must be idempotent; outputs must be traceable.
- External systems must emit lineage and audit events.
- Detailed surfaces and plugin coverage: DDB-03.09 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md`.
