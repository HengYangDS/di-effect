# di-effect-governance

Governance helpers for di-effect.

Focus:
- Data asset catalog entries
- Lineage graph primitives
- Ownership metadata normalization
- Access control + redaction helpers
- Audit event payloads
- Optional DataHub/OpenLineage adapters

Public API notes:
- `di_effect_governance.assets.DataAssetRef`
- `di_effect_governance.catalog.Catalog`
- `di_effect_governance.lineage.LineageGraph`
- `di_effect_governance.access.AccessPolicy`
- `di_effect_governance.redaction.redact_from_metadata`
- `di_effect_governance.audit.build_audit_event`
- `di_effect_governance.data_map.build_data_map_view`
- `di_effect_governance.data_map.diff_data_map_snapshots`
- `di_effect_governance.data_map.compute_data_map_impact`
- `di_effect_governance.datahub.build_datahub_catalog_payload`
- `di_effect_governance.datahub.emit_datahub_catalog`
- `di_effect_governance.openlineage.openlineage_run_event`
- `di_effect_governance.openlineage.emit_openlineage_event`
