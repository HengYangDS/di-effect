# Local Run Parity

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Orchestration Adapters](../03_ADAPTERS.md)

> **Goal**: Execute the same PipelineSpec locally with deterministic semantics.

Key takeaways:

- The same spec runs locally and in orchestration.
- Execution order is deterministic via `validate_spec`.
- Overrides inject test data without changing the graph.
- Canonical PipelineSpec and AdapterContext examples live in Canonical Examples (see
  [Canonical Examples](../90_APPENDIX/13_CANONICAL_EXAMPLES.md)).

---

## Acceptance Gates - Executable Checklist

Notes:

- Test names below are illustrative; keep one canonical name per gate in extension CI.
- Record evidence in CI artifacts (logs + fixtures + export snapshots).
- Use [RUN-10](../../reference/05_RUNBOOK_REGISTRY.md) with `--pytest-args -k <check>` for the
  examples below.

| Gate                          | Evidence                                       | Minimal check (keyword)                           |
| ----------------------------- | ---------------------------------------------- | ------------------------------------------------- |
| Spec determinism              | Stable step/edge order across runs             | `pipeline_determinism`                            |
| Export ordering               | Stable export identifiers + ordering           | `export_ordering`                                 |
| Adapter parity                | Local Injector vs adapter export equivalence   | `adapter_parity`                                  |
| Runtime context normalization | Canonical run_id/task_id/schedule_time/attempt | `runtime_context_normalization`                   |
| Conflict rules                | Known conflicts resolved deterministically     | `policy_conflict_resolution`                      |
| Metadata schema lint          | CI strict validation passes                    | [SSOT-11](../../reference/05_RUNBOOK_REGISTRY.md) |

---

## Integration Acceptance (Minimum)

> **Goal**: Validate non-orchestrator integrations with lightweight evidence.

| Capability        | Evidence artifact                 | Verification signal    |
| ----------------- | --------------------------------- | ---------------------- |
| Lineage           | lineage export snapshot           | graph renders          |
| Catalog/data map  | catalog ingest report             | dataset searchable     |
| BI/semantic layer | BI model snapshot + access policy | dashboard connects     |
| Data quality      | quality report + thresholds       | `quality.pass` signal  |
| API/sharing       | API contract + audit logs         | audit sink receives    |
| Source resilience | failover audit events + staleness | freshness within bound |

Notes:

- Use Integration Acceptance Checklist (Minimum) as the acceptance checklist (see
  [Integration Acceptance Checklist
  (Minimum)](../90_APPENDIX/19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)).
- Integration landing guidance is in
  [Data Platform - Integration Recommendations](../12_INTEGRATION_RECOMMENDATIONS.md).
- Source resilience evidence is required only when `source.candidates` is configured.

---

## Integration Adapter Test Matrix (Minimum)

> **Goal**: Map adapter tests to acceptance evidence with minimal coverage.

| Capability        | Test focus                   | CI check (keyword) | Evidence artifact       | Gate |
| ----------------- | ---------------------------- | ------------------ | ----------------------- | ---- |
| Lineage           | export + event schema        | `lineage_export`   | lineage export snapshot | P1   |
| Catalog/data map  | ingest + ownership fields    | `catalog_ingest`   | ingest report           | P1   |
| BI/semantic layer | BI metadata + access tags    | `bi_metadata`      | BI model snapshot       | P2   |
| Data quality      | check execution + thresholds | `quality_checks`   | quality report          | P1   |
| API/sharing       | audit events + SLA fields    | `api_audit`        | audit log extract       | P1   |

Notes:

- Gates are minimal; tighten to org policy as needed.
- Keep artifacts deterministic and stored in CI evidence.

---

## CI Evidence Template

Template (store one artifact per gate run):

```text
gate: adapter_parity
spec: orders_etl
adapter: dagster
commit: <sha>
artifacts:
  - logs/adapter_parity.log
  - exports/orders_etl/dagster/export.json
  - comparisons/orders_etl/dagster_vs_local.json
result: pass
```

Notes:

- Keep export snapshots deterministic and versioned.
- Include a comparison summary (counts + ordering diff) in CI artifacts.

```python
from typing import Dict, List, Set
from graphlib import CycleError, TopologicalSorter

from di_effect_data.pipeline.spec.core import PipelineSpec

try:
    import networkx as nx
except ImportError:
    nx = None


def validate_spec(spec: PipelineSpec) -> List[str]:
    if nx is not None:
        graph = nx.DiGraph()
        graph.add_nodes_from([s.name for s in spec.steps])
        graph.add_edges_from(spec.edges)
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("Pipeline graph contains a cycle")
        return list(nx.topological_sort(graph))

    deps: Dict[str, Set[str]] = {s.name: set() for s in spec.steps}
    for src, dst in spec.edges:
        deps.setdefault(dst, set()).add(src)
        deps.setdefault(src, set())
    try:
        return list(TopologicalSorter(deps).static_order())
    except CycleError:
        raise ValueError("Pipeline graph contains a cycle")
```

Notes:

- `validate_spec` defines deterministic execution order.
- DI dependencies still resolve inside each step.
- Result objects are returned for full error visibility.
- Data movement is external; inject data via overrides for local tests.
