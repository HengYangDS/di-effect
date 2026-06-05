# Governance Examples

`governance/` owns data-platform examples for quality, lineage, catalog access, compliance, and
external governance runtime profiles.

## Public Examples

| File                                                     | Focus                                        |
| -------------------------------------------------------- | -------------------------------------------- |
| [`quality_lineage.py`](quality_lineage.py)               | Quality checks and lineage records.          |
| [`datahub_integration.py`](datahub_integration.py)       | Catalog metadata emission.                   |
| [`catalog_access.py`](catalog_access.py)                 | Catalog-backed governance workflow.          |
| [`compliance.py`](compliance.py)                         | Compliance and cost guardrail workflow.      |
| [`external_runtime_profile/`](external_runtime_profile/) | External governance runtime profile fixture. |

Private `_...` directories hold implementation support for the public examples.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.governance.quality_lineage
di-effect repo workflow examples --example examples.data_platform.governance.datahub_integration
di-effect repo workflow examples --example examples.data_platform.governance.catalog_access
di-effect repo workflow examples --example examples.data_platform.governance.compliance
```

## Related Subjects

- [`../observability/`](../observability/): monitoring and health examples.
- [`../quant/`](../quant/): workflows that publish governance metadata.

## Projection Contract

Orchestrator-facing governance examples precompile sources before projection:

```python
compile_orchestration_source(...)
```
