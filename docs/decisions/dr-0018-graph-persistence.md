---
subject: di-effect:decision:dr-0018
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/graph/core.py
    - ../../packages/di-effect-core/src/di_effect_core/graph/stats.py
decision_id: DR-0018
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-01-26
record_reviewed: 2026-11-15
---

# DR-0018: Dependency Graph Export Format

## Context

Dependency graphs serve debugging, reviews and CI rules. The format has to be readable by a person
and by a machine without pulling heavy rendering dependencies into the core.

The question is how the dependency graph is exported and summarized for human review, automated
tooling and diagnostics. Two invariants bound the answer:

- Determinism: the export order is stable, so two exports can be compared line by line.
- No side effects: an export writes no file and performs no I/O.

The export has to meet six functional requirements:

- A human-readable format for documentation.
- Structured JSON for CI and tooling.
- Structured statistics for monitoring and diagnostics.
- Stable dependencies and straightforward testing.
- Explicit sorting, so the output is deterministic across runtime versions.
- Preserved DepKey identity metadata (key type and canonical string) in exports.

It rests on three assumptions:

- Export only: graph export is diagnostic, and storage is external.
- Stable identifiers: node identifiers include DepKey metadata
  ([DR-0030](dr-0030-dependency-key-policy.md)).
- Small payloads: export payloads serve review and CI, not large analytics.

Other owners set the constraints, and this record refers to them without restating them:

- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Immutability: an export must not modify graph state ([DR-0001](dr-0001-immutability.md)).
- Scope semantics: scope naming follows [DR-0005](dr-0005-scope-abstraction.md).
- DepKey identity: key metadata follows [DR-0030](dr-0030-dependency-key-policy.md).
- Observability: an export returns data only; it prints nothing and writes nothing
  ([DR-0011](dr-0011-observability-strategy.md)).
- Dependency policy: avoid heavy rendering libraries in the core export path. Optional renderers
  belong in extensions.
- Dependency reuse: use the standard-library `json` module, with `orjson` as the optional
  performance extra, and reuse `networkx` for graph analysis when the relevant scope requires it.
- Typing portability: typing names come from the standard library. Runtime backport wrappers are
  retired ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after
  a new ruling on Python portability ([DR-0032](dr-0032-python-portability-boundary.md)).
- Project standard: simple value objects use
  [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Dependency versions: the package manifest owns the dependency ranges.
- Compatibility and dependency policy are referenced here, not duplicated.

## Decision

The dependency graph is exported in both Mermaid and JSON, with stable ordering.

Each component has one owner in the code:

| Component      | Data structure                                                                                                                                            | Reason                                |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| Mermaid export | [`DependencyGraph.to_mermaid`](../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                            | Human review in Markdown              |
| JSON export    | [`DependencyGraph.to_json`](../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                               | CI analysis and tooling               |
| Metadata       | `node_count` and `edge_count`                                                                                                                             | Stable diagnostics                    |
| Statistics     | [`GraphStatistics`](../../packages/di-effect-core/src/di_effect_core/graph/stats.py)                                                                      | Monitoring and debugging              |
| Key metadata   | [`NameKey`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) and [`TypeKey`](../../packages/di-effect-core/src/di_effect_core/keys/core.py) | Preserve DepKey type and canonical ID |

The export follows four rules:

- Edge direction: an edge runs from the dependency to the dependent.
- Node identifier: `key_id` has the form `kind:canonical`, for example `type:pkg.Class` or
  `name:cache.redis`.
- Key metadata: JSON carries `kind`, `canonical`, `display`, `module` and `qualname` for a
  `TypeKey`, and `kind`, `canonical` and `display` for a `NameKey`.
- Ordering: nodes and edges are sorted by `key_id`.

The statistics carry six fields:

- `node_count`: the number of nodes in the graph.
- `edge_count`: the number of edges in the graph.
- `scope_distribution`: a mapping from scope name to count. The prior name `scoped` is normalized
  to `request`, and `session` is included.
- `is_dag`: true if the graph is acyclic.
- `avg_dependencies`: the average number of dependencies per node.
- `max_dependencies`: a tuple of node identifier, node name and dependency count for the most
  dependent node, or `None`.

Each format has a strength and a limit:

| Format  | Strength                                            | Limit                                    |
| ------- | --------------------------------------------------- | ---------------------------------------- |
| Mermaid | GitHub renders it natively, and it is diff-friendly | Limited interactivity                    |
| JSON    | Tool-friendly and stable                            | Not human-friendly without visualization |

Four rules guide the choice between them:

- Use Mermaid for documentation and pull request review.
- Use JSON for CI rules and tooling.
- Export both when possible.
- Use `GraphStatistics` for monitoring and diagnostics.

Each invariant leads to one part of the design. Determinism gives stable ordering in the exports.
Dual use, by people and by tools, gives the two output formats.

## Alternatives Rejected

The record weighed three other forms and adopted none:

| Option          | Assessment                       | Conclusion  |
| --------------- | -------------------------------- | ----------- |
| Graphviz or PNG | Heavy dependencies, binary diffs | Not adopted |
| JSON only       | No human-readable output         | Not adopted |
| Mermaid only    | No structured tooling input      | Not adopted |

The assessment column is the whole reason the record gives for each.

## Consequences and Boundary

The decision has four advantages:

- Dual use: human review and CI automation.
- Stable diffs: deterministic ordering.
- Low dependency: no heavy graph libraries.
- Observable: a statistics object for monitoring and alerts.

It carries two risks:

| Risk           | Impact             | Level  | Mitigation                      |
| -------------- | ------------------ | ------ | ------------------------------- |
| Schema changes | Tool breakage      | Medium | Schema versioning in JSON       |
| Large graphs   | Readability issues | Medium | Provide filters at caller layer |

The record sets four acceptance conditions for the implementation:

1. Exports are pure functions with no I/O.
2. Ordering is deterministic across runs.
3. Schema versioning is applied to incompatible JSON changes.
4. Statistics output is immutable and deterministic.

Four rules keep the exports compatible:

- Mermaid: use the baseline flowchart syntax that GitHub supports.
- JSON: include `schema_version` for backward compatibility.
- Scope naming: normalize prior scope values during export.
- Encoding: prefer `orjson` if it is available, and fall back to the standard-library `json` module
  with sorted keys.

The boundary of the record:

- It defines the export formats and the statistics output, and it applies to
  [di-effect-core](../../packages/di-effect-core/README.md).
- Storage, transport and rendering are out of scope. The record names three non-goals: no database
  or remote storage integration, no protobuf or flatbuffers in the core, and no image rendering in
  the core, which exports text only.
- Exports return strings only and perform no I/O. Serialization stays in memory, and the caller
  handles storage and transport.
- Graph export is for diagnostics only.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

The core exports data only, and callers handle I/O. The
[appendix](dr-0018-graph-persistence/appendix.md) holds the boundary diagram.

## Evidence and Revisit

The code owns the exports: `DependencyGraph.to_mermaid`, `DependencyGraph.to_json` and
`DependencyGraph.get_statistics` in
[`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py), `GraphStatistics`
in [`graph/stats.py`](../../packages/di-effect-core/src/di_effect_core/graph/stats.py), `key_id` in
[`keys/identity.py`](../../packages/di-effect-core/src/di_effect_core/keys/identity.py) and
`key_metadata` in
[`keys/description.py`](../../packages/di-effect-core/src/di_effect_core/keys/description.py).

Checked on 2026-11-15, these parts of the decision hold in the code:

- A probe built a graph with one `TypeKey` that depends on one `NameKey`. `to_mermaid` and
  `to_json` each returned a `str`. The JSON nodes came out sorted by `key_id`, and the one edge ran
  from the `NameKey` to the `TypeKey`. The `TypeKey` node carried the five metadata fields and the
  `NameKey` node the three. A second probe built one graph twice, adding the same three edges in
  two different orders: the two JSON exports were equal, the two Mermaid exports were equal, and
  the two statistics objects were equal.
- `to_json` writes `schema_version` as `1.1`. Beside the fields this record names, each node
  carries `id`, `name`, `scope` and `dependencies`, and each edge carries `lazy`.
- `graph/core.py` and `graph/stats.py` hold no call that opens a file, prints, writes or logs.
- `GraphStatistics` is an `attrs.frozen` class with the six fields, and assigning to a field
  raises `FrozenInstanceError`. A node without a registration is counted under the scope name
  `unknown`.
- `_normalize_scope_name` in `graph/core.py` maps `scoped` to `request` and leaves `session` as it
  is. The `Scope` enum in
  [`registry/scope.py`](../../packages/di-effect-core/src/di_effect_core/registry/scope.py) has no
  member with the value `scoped`, and `graph/core.py` is the only file under `packages/` that holds
  `scoped` as a string literal.
- `_dump_json` uses `orjson` when it is available and otherwise calls `json.dumps` with sorted
  keys. `detect_cycles_full` uses `networkx` when it is available and otherwise falls back to
  `detect_cycles`. The package manifest declares `orjson` under the extra `orjson` and `networkx`
  under the extra `graph`. Neither library is installed in the probe interpreter, so the two
  optional branches were read and not run.
- A search of the tracked files under `packages/` for protobuf and flatbuffers prints no match.
  The same search for `graphlib` prints three files there. The lock file names `protobuf` as a
  dependency of fourteen third-party distributions, `dagster` and `ray` among them, and of no
  `di-effect` package.

Checked on the same day, the code differs from the decision in three ways. None is repaired here.

- The Mermaid export does not use `key_id` as its node identifier. `_mermaid_id` replaces every
  character of the `key_id` that is not an ASCII letter, a digit or an underscore by an
  underscore. Two
  keys that differ only in such a character get the same Mermaid identifier: in a probe the name
  keys `cache.redis` and `cache_redis` both became `name_cache_redis`, and the JSON export kept
  two distinct identifiers. The revisit trigger below names a disagreement between Mermaid and
  JSON about canonical key identity.
- `is_dag` ignores lazy edges, and `edge_count` includes them. `get_statistics` tests for cycles
  over the strong edges only. In the probe a strong edge with a lazy edge back gave `is_dag` true
  and an `edge_count` of 2, and the same cycle with two strong edges gave `is_dag` false.
- The statistics object is not immutable in depth. Its field `scope_distribution` is a plain
  `dict`, and the probe added an entry to it in place. The fourth acceptance condition holds for
  the attributes of the object and not for the content of that mapping.

The original record carried two sketches. The payload sketch showed `schema_version` as `1.0` and
nodes without `id` and `name`, which is not what `to_json` writes today, so the sketch was dropped.
The statistics sketch copied `GraphStatistics`, which the code owns.

By its test names, [`test_graph.py`](../../tests/unit/di_effect_core/test_graph.py) exercises both
exports, the statistics, the mapping of `scoped` to `request`, both encoders and the rule that
lazy edges are ignored for cycles. The tests were not run for this review.

The record supersedes ADR-019, Dependency Graph Visualization, which the
[decision index](README.md) lists as superseded on 2026-01-21. The change table below records the
merge of the visualization scope under version 2.2.

Related records: [DR-0001](dr-0001-immutability.md) for the immutability of core data structures,
[DR-0005](dr-0005-scope-abstraction.md) for the scope abstraction,
[DR-0011](dr-0011-observability-strategy.md) for the observability strategy and
[DR-0030](dr-0030-dependency-key-policy.md) for the dependency key policy. The external tools are
[Mermaid](https://mermaid.js.org/), [networkx](https://networkx.org/) and
[orjson](https://pypi.org/project/orjson/).

Revisit if Mermaid and JSON disagree about dependency direction, canonical key identity, stable
ordering, or the documented graph statistics.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record
changed as follows:

| Version | Date       | Class    | Change                                                                     |
| ------- | ---------- | -------- | -------------------------------------------------------------------------- |
| 2.3     | 2026-01-26 | Amended  | Add DepKey metadata to exports                                             |
| 2.2     | 2026-01-26 | Amended  | Rename to export format; add statistics SSOT and merge visualization scope |
| 1.0     | 2026-01-21 | Accepted | Initial export format                                                      |
