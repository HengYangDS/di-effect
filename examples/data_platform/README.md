# Data Platform Examples

`data_platform/` is the single examples owner for data-platform capabilities. It replaces the
previous split between data-platform folders and separate solution/posture folders.

## Leaves

| Leaf                               | Owner subject                                                                    |
| ---------------------------------- | -------------------------------------------------------------------------------- |
| [`ingestion/`](ingestion/)         | Source connectors and storage entrypoints.                                       |
| [`cdc_pit/`](cdc_pit/)             | CDC event handling and point-in-time state.                                      |
| [`fusion/`](fusion/)               | Multi-source merge and multi-sink fanout.                                        |
| [`quant/`](quant/)                 | Quantitative market-data workflows.                                              |
| [`governance/`](governance/)       | Quality, lineage, catalog, compliance, and external governance profile examples. |
| [`observability/`](observability/) | Monitoring and health snapshots.                                                 |
| [`orchestration/`](orchestration/) | Service orchestration examples.                                                  |
| [`streaming/`](streaming/)         | Stream and micro-batch processing.                                               |
| [`feature_store/`](feature_store/) | Feature-store reference pipeline.                                                |
| [`hot_path/`](hot_path/)           | Hot-path reconciliation specs and projections.                                   |

`_runtime/` contains shared data-platform helper code. Runtime artifacts still route to root `var/`,
not to this subtree.

## Projection Contract

Orchestrator-facing examples precompile sources before projection:

```python
compile_orchestration_source(...)
```
