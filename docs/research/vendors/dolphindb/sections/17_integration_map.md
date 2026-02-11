# 17 Closeout Summary: Integration Map

## DDB-17.01 External System Integration Map

Goal: define the boundary of DolphinDB integrations within the quant platform.

Typical integrations:

- Messaging/streams: Kafka to stream tables to engines/subscriptions.
- Object storage: cold archive, batch export/import.
- Research env: Python/Java/C++ SDKs + JDBC/ODBC.
- Training systems: AI DataLoader as the training data entry point.

Principles:

- Inputs must be idempotent; outputs must be traceable.
- External systems must emit lineage and audit events.
