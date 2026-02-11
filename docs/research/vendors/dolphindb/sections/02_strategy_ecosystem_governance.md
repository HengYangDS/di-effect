# 02 POC and Strategy: Full-Potential Strategy (Ecosystem and Governance)

## 2.8 API, Ecosystem, and Governance

### 2.8.1 API and ecosystem

- Python/Java as primary entry points for research and trading.
- Kafka/MQTT/HTTP plugins for data sources and outbound feeds.
- AI DataLoader for factor and model training pipelines.

### 2.8.2 Governance and operations

- Partition-level backup and restore with monitoring.
- SSO/OAuth for unified authentication and RBAC.
- Configuration change control aligned with compatibility levels.

### 2.8.3 Performance and reliability

- Partition pruning is the primary optimization target.
- Separate streaming from batch jobs to reduce interference.
- Critical stream tables use Raft HA.
