# 17 Closeout Summary: Integration Map

## 17.1 External System Integration Map

Goal: define the boundary of DolphinDB integrations within the quant platform.

Typical integrations:

- Messaging/streams: Kafka -> stream tables -> engines/subscriptions.
- Object storage: cold archive, batch export/import.
- Research env: Python/Java/C++ SDKs + JDBC/ODBC.
- Training systems: AI DataLoader as the training data entry point.

Principles:

- Inputs must be idempotent; outputs must be traceable.
- External systems must emit lineage and audit events.
