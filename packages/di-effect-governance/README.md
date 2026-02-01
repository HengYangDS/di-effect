# di-effect-governance

Governance helpers for di-effect.

Focus:
- Data asset catalog entries
- Lineage graph primitives
- Ownership metadata normalization
- Optional DataHub/OpenLineage adapters

Public API notes:
- `di_effect_governance.assets.DataAssetRef`
- `di_effect_governance.catalog.Catalog`
- `di_effect_governance.lineage.LineageGraph`
- `di_effect_governance.datahub.build_datahub_catalog_payload`
- `di_effect_governance.datahub.emit_datahub_catalog`
- `di_effect_governance.openlineage.openlineage_run_event`
- `di_effect_governance.openlineage.emit_openlineage_event`
