# Reference Services (Local)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Provide runnable stacks for lineage, data map, and monitoring.

Key takeaways:

- Lineage + data map services are optional and decoupled.
- Monitoring is adapter-driven; these stacks are demo defaults.

| Capability  | Service          | Compose                                                   | URL                     | Default               |
| ----------- | ---------------- | --------------------------------------------------------- | ----------------------- | --------------------- |
| Lineage API | Marquez          | `tools/lineage/docker-compose.marquez.yml` (RUN-33)       | `http://localhost:5000` | no auth (local)       |
| Lineage UI  | Marquez Web      | `tools/lineage/docker-compose.marquez.yml` (RUN-33)       | `http://localhost:3001` | no auth (local)       |
| Catalog API | DataHub GMS      | `tools/datahub/docker-compose.datahub.yml` (RUN-33)       | `http://localhost:8086` | no auth (local)       |
| Catalog UI  | DataHub UI       | `tools/datahub/docker-compose.datahub.yml` (RUN-33)       | `http://localhost:9002` | `admin/ChangeMe_123!` |
| Data map    | FastAPI data map | `tools/data_map/docker-compose.data-map.yml` (RUN-33)     | `http://localhost:8000` | no auth (local)       |
| Monitoring  | Prometheus       | `tools/monitoring/docker-compose.monitoring.yml` (RUN-33) | `http://localhost:9090` | no auth (local)       |
| Monitoring  | Grafana          | `tools/monitoring/docker-compose.monitoring.yml` (RUN-33) | `http://localhost:3003` | `admin/ChangeMe_123!` |

Notes:

- Most compose files share the external network `tools_default`.
- Create the network once if missing (RUN-27).
- DataHub quickstart uses its own `di_effect_datahub_network` and internal Kafka/MySQL/Elasticsearch
  with port offsets.
- DataHub images default to the Huawei mirror; override `DATAHUB_*_IMAGE` vars to use upstream
  registries.
- UI credentials are sourced from `tools/datahub/user.props`.
