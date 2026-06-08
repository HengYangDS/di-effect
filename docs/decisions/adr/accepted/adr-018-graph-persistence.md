---
id: ADR-018-graph-persistence
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.3
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Dependency Graph Export Format
supersedes: ADR-019
superseded_by:
links:
---

# ADR-018: Dependency Graph Export Format

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.3
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Supersedes**: ADR-019
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Module / graph export
  and statistics
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines export formats and statistics outputs; storage,
> transport, and rendering are out of scope; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Ops Note**: Exports return strings only and perform no I/O
> ([ADR-011](adr-011-observability-strategy.md)).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Export graphs for diagnostics only; serialization stays in-memory and storage/transport
> is handled externally.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

Dependency graphs are essential for debugging, reviews, and CI rules. We need a format that is
human-readable and machine-readable without forcing heavy rendering dependencies.

---

## Problem Statement

**Core Question**: How should the dependency graph be exported and summarized for human review,
automated tooling, and diagnostics?

### First-Principles Requirements - Invariants

- **Determinism**: Export order must be stable for diffing.
- **No side effects**: Export must not write files or perform I/O.

### Functional Requirements

- Human-readable format for documentation.
- Structured JSON for CI and tooling.
- Structured statistics for monitoring and diagnostics.
- Stable dependencies and straightforward testing.
- Explicit sorting for deterministic output across runtime versions.
- Preserve DepKey identity metadata (key type and canonical string) in exports.

### Assumptions

- **Export-only**: Graph export is diagnostic; storage is external.
- **Stable IDs**: Node identifiers include DepKey metadata
  ([ADR-030](adr-030-dependency-key-policy.md)).
- **Small payloads**: Export payloads are intended for review and CI, not huge analytics.

### Non-Goals

- **Graph storage**: No database or remote storage integration.
- **Binary formats**: No protobuf/flatbuffers in core.
- **Rendering**: Core does not render images; it exports text only.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Immutability**: Export must not modify graph state ([ADR-001](adr-001-immutability.md)).
- **Scope semantics**: Scope naming follows [ADR-005](adr-005-scope-abstraction.md).
- **DepKey identity**: Key metadata follows [ADR-030](adr-030-dependency-key-policy.md).
- **Observability**: Return data only, no prints or writes
  ([ADR-011](adr-011-observability-strategy.md)).
- **Dependency Policy**: Avoid heavy rendering libraries in the core export path; optional renderers
  belong in extensions.
- **Dependency reuse**: Use stdlib `json` with optional `orjson` as the Python 3.12+ performance
  extra; reuse networkx for graph analysis when the relevant scope requires it.

**Continued**:

- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Export both Mermaid and JSON with stable ordering.

### Key Object Mapping - SSOT

| Component      | Data Structure                                                                                                                                                      | Rationale                             |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| Mermaid export | [`DependencyGraph.to_mermaid`](../../../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                                | Human review in Markdown              |
| JSON export    | [`DependencyGraph.to_json`](../../../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                                   | CI analysis and tooling               |
| Metadata       | node_count, edge_count                                                                                                                                              | Stable diagnostics                    |
| Statistics     | [`GraphStatistics`](../../../../packages/di-effect-core/src/di_effect_core/graph/stats.py)                                                                          | Monitoring and debugging              |
| Key metadata   | [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) / [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) | Preserve DepKey type and canonical ID |

### Export Semantics - SSOT

- **Edge direction**: dependency -> dependent.
- **Node identifier**: `key_id` uses `kind:canonical` (for example `type:pkg.Class`,
  `name:cache.redis`).
- **Key metadata**: JSON includes `{kind, canonical, display, module, qualname}` for TypeKey and
  `{kind, canonical, display}` for NameKey.
- **Ordering**: sort nodes and edges by key_id.

### Statistics Semantics - SSOT

- **node_count**: number of nodes in the graph.
- **edge_count**: number of edges in the graph.
- **scope_distribution**: mapping of scope name -> count (normalize prior `scoped` to `request`;
  include `session`).
- **is_dag**: True if the graph is acyclic.
- **avg_dependencies**: average number of dependencies per node.
- **max_dependencies**: tuple of (node_id, node_name, dep_count) for the most dependent node, or
  None.

---

## Rationale

### Mermaid

- **Strengths**: GitHub renders it natively; diff-friendly.
- **Constraints**: Limited interactivity.

### JSON

- **Strengths**: Tool-friendly and stable.
- **Constraints**: Not human-friendly without visualization.

---

## Selection Guidance

- Use Mermaid for documentation and PR review.
- Use JSON for CI rules and tooling.
- Export both when possible.
- Use [`GraphStatistics`][implementation-stats-implementation] for monitoring and diagnostics.

### Derivation Steps - From Invariants to Design

1. Determinism -> stable ordering in exports.
1. Dual use -> Mermaid and JSON outputs.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core export"]
 direction TB
 G["DependencyGraph"]:::core
 M["to_mermaid"]:::core
 J["to_json"]:::core
 S["get_statistics"]:::core
 G --> M
 G --> J
 G --> S
 end
 subgraph User["User handling"]
 direction TB
 D["Docs"]:::user
 C["CI tools"]:::user
 L["Logs/metrics"]:::user
 end
 M --> D
 J --> C
 S --> L
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Core exports data only; I/O is handled by callers.

---

## Impact Assessment

### Advantages

- **Dual use**: Human review and CI automation.
- **Stable diffs**: Deterministic ordering.
- **Low dependency**: No heavy graph libraries.
- **Observable**: Statistics object for monitoring and alerts.

### Risks and Mitigations

| Risk           | Impact             | Level  | Mitigation                      |
| -------------- | ------------------ | ------ | ------------------------------- |
| Schema changes | Tool breakage      | Medium | Schema versioning in JSON       |
| Large graphs   | Readability issues | Medium | Provide filters at caller layer |

**Acceptance**: Implementation stage only.

1. Exports are pure functions with no I/O.
1. Ordering is deterministic across runs.
1. Schema versioning is applied to incompatible JSON changes.
1. Statistics output is immutable and deterministic.

---

## Compatibility Strategy

- **Mermaid**: Use baseline flowchart syntax supported by GitHub.
- **JSON**: Include schema_version for backward compatibility.
- **Scope naming**: Normalize prior scope values during export.
- **Encoding**: Prefer `orjson` if available; fall back to stdlib `json` with sorted keys.

---

## Alternatives

| Option          | Assessment                       | Conclusion  |
| --------------- | -------------------------------- | ----------- |
| Graphviz or PNG | Heavy dependencies, binary diffs | Not adopted |
| JSON only       | No human-readable output         | Not adopted |
| Mermaid only    | No structured tooling input      | Not adopted |

---

## References

- **[ADR-001](adr-001-immutability.md)**: Immutability for core data structures
- **[ADR-005](adr-005-scope-abstraction.md)**: Scope abstraction
- **[ADR-011](adr-011-observability-strategy.md)**: Observability strategy
- **[ADR-030](adr-030-dependency-key-policy.md)**: Dependency key policy
- Mermaid: <https://mermaid.js.org/>
- networkx: <https://networkx.org/>
- orjson: <https://pypi.org/project/orjson/>

---

## Appendix

### Design Prototypes - Representative Examples

#### Export Payload Sketch - Illustrative Only

```python
payload = {
    "schema_version": "1.0",
    "nodes": [
        {
            "key_id": "type:pkg.Type",
            "key": {
                "kind": "type",
                "canonical": "pkg.Type",
                "display": "Type",
                "module": "pkg",
                "qualname": "Type",
            },
            "scope": "request",
            "dependencies": [],
        },
    ],
    "edges": [
        {"from": "name:pkg.dep", "to": "type:pkg.Type"},
    ],
    "metadata": {"node_count": 1, "edge_count": 1},
}
```

#### GraphStatistics Data Object - Illustrative Only

```python
from attrs import frozen
from typing import Dict, Optional, Tuple


@frozen(slots=True)
class GraphStatistics:
    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                            | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | -------------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.3     | 2026-01-26 | Amended      | Add DepKey metadata to exports                                             | Changes active ruling while preserving the decision identity.      | frontmatter + [Decision Change Ledger](#decision-change-ledger)         |
| 2.2     | 2026-01-26 | Amended      | Rename to export format; add statistics SSOT and merge visualization scope | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.0     | 2026-01-21 | Accepted     | Initial export format                                                      | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-stats-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/graph/stats.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
