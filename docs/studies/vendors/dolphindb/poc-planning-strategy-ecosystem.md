---
Status: stable
Date: 2026-04-14
---

# POC and Strategy: Full-Potential Strategy (Ecosystem and Governance)

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-02.08 API, Ecosystem, and Governance

### DDB-02.08.01 API and ecosystem

- Python/Java as primary entry points for research and trading.
- Kafka, MQTT, and HttpClient plugins for data sources and outbound feeds.
- AI DataLoader for factor and model training pipelines.
- Integration surfaces and extensions: DDB-03.09 in
  [integration-ecosystem.md](integration-ecosystem.md).

### DDB-02.08.02 Governance and operations

- Partition-level backup and restore with monitoring.
- SSO/OAuth for unified authentication and RBAC.
- Configuration change control aligned with compatibility levels.

### DDB-02.08.03 Performance and reliability

- Partition pruning is the primary optimization target.
- Separate streaming from batch jobs to reduce interference.
- Critical stream tables use Raft HA.