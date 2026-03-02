# Data Map and Lineage Visualization

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Provide a human-facing data map without exposing business logic.

Key takeaways:

- Data map is a catalog + lineage UI built from metadata and dataset edges.
- Visualization uses exported lineage graphs; no step code access required.
- Ownership and policy tags drive search, filters, and access.

| Surface          | Source                                | Adapter                       | Notes                               |
| ---------------- | ------------------------------------- | ----------------------------- | ----------------------------------- |
| Data map UI      | catalog + lineage events              | DataHub/OpenMetadata/Amundsen | dataset-centric, no script access   |
| Lineage graph    | `inputs/outputs` + `spec.edges`       | OpenLineage + graph export    | render dataset + step DAG           |
| Search/ownership | `catalog.*` + `ownership.*`           | catalog adapter               | team ownership + discoverability    |
| Policy filtering | `catalog.tier`, `governance.*`, `env` | governance adapter            | gated visibility by role and policy |

Notes:

- Keep dataset identifiers stable (namespace + name + version).
- Publish both dataset lineage and step DAG for faster debugging.
- Provide read-only views for auditors and reviewers.

Implementation anchor (minimal):

```python
from di_effect_data.data_map import build_data_map_snapshot

snapshot = build_data_map_snapshot([pipeline_spec], release_version="v1")
```
