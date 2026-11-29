# Governance Examples

`governance/` owns data-platform examples for quality, lineage, catalog governance, and compliance.

Catalog and lineage examples emit
metadata-shaped payloads; they do not make DataHub, OpenMetadata, OpenLineage, or any external
portal the semantic owner of current support.

The Python public modules are payload runners: `main()` returns `dict[str, object]`.

## Public Examples

| File                                               | Current role                                                  |
| -------------------------------------------------- | ------------------------------------------------------------- |
| [`quality_lineage.py`](quality_lineage.py)         | Repo-owned quality checks and lineage records.                |
| [`datahub_integration.py`](datahub_integration.py) | Catalog metadata emission payload, not portal execution.      |
| [`catalog_governance.py`](catalog_governance.py)   | Governance pipeline with IR emission and local metadata refs. |
| [`compliance.py`](compliance.py)                   | Compliance and cost guardrail payloads.                       |

Private `_...` directories hold implementation support for the public examples.

---

## Run

```bash
python -m examples.data_platform.governance.quality_lineage
python -m examples.data_platform.governance.datahub_integration
python -m examples.data_platform.governance.catalog_governance
python -m examples.data_platform.governance.compliance
```

---

## Related Subjects

- [`../observability/`](../observability): monitoring and health examples.
- [`../quant/`](../quant): workflows that publish governance metadata.
