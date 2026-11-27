"""Payload builders for the catalog governance example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.graph.lineage import LineageGraph
from di_effect_data.artifacts.bi_contract import build_bi_contract
from di_effect_data.artifacts.data_api_contract import data_api_contract_from_spec
from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.artifacts.snapshots.data_map import filter_data_map_snapshot
from di_effect_data.artifacts.snapshots.data_map import index_data_map_snapshot
from di_effect_data.ir.execution.emit import emit_pipeline_ir
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import Catalog
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.catalog.datahub import build_datahub_catalog_payload
from di_effect_governance.lineage.data_map import build_data_map_view
from di_effect_governance.lineage.openlineage import openlineage_run_event
from di_effect_governance.policy.access import AccessPolicy
from di_effect_governance.policy.access import AccessRule
from examples.data_platform.governance._catalog_access.constants import ACCESS_ACTOR
from examples.data_platform.governance._catalog_access.constants import ACCESS_ENV
from examples.data_platform.governance._catalog_access.constants import ACCESS_ROLE
from examples.data_platform.governance._catalog_access.constants import CATALOG_TIER
from examples.data_platform.governance._catalog_access.constants import DATAHUB_ENV
from examples.data_platform.governance._catalog_access.constants import DATAHUB_PLATFORM
from examples.data_platform.governance._catalog_access.constants import GOV_CLASSIFICATION
from examples.data_platform.governance._catalog_access.constants import GOV_REGION
from examples.data_platform.governance._catalog_access.constants import LINEAGE_INPUTS
from examples.data_platform.governance._catalog_access.constants import LINEAGE_OUTPUTS
from examples.data_platform.governance._catalog_access.constants import REDACTION_KEYS
from examples.data_platform.governance._catalog_access.constants import RUN_ID
from examples.data_platform.governance._catalog_access.constants import SNAPSHOT_TIME
from examples.data_platform.governance._catalog_access.pipeline import build_catalog_governance_spec

# ============================================================================
# Private Helpers
# ============================================================================


def _build_catalog_governance_payload() -> dict[str, object]:
    """Build the catalog governance payload."""
    spec = build_catalog_governance_spec()
    ir_envelope = emit_pipeline_ir(spec)["envelope"]
    bi_contract = build_bi_contract(spec.metadata).to_dict()
    data_api_contract = data_api_contract_from_spec(spec).to_dict()
    snapshot = build_data_map_snapshot(spec, snapshot_time=SNAPSHOT_TIME)
    data_map_index = index_data_map_snapshot(snapshot)
    data_map_search = filter_data_map_snapshot(snapshot, tier=CATALOG_TIER)
    access_policy = AccessPolicy(
        allow=(
            AccessRule(
                allow=True,
                roles=(ACCESS_ROLE,),
                tiers=(CATALOG_TIER,),
                classifications=(GOV_CLASSIFICATION,),
                regions=(GOV_REGION,),
            ),
        ),
        default_allow=False,
    )

    data_map_view = build_data_map_view(
        snapshot,
        role=ACCESS_ROLE,
        actor=ACCESS_ACTOR,
        access_policy=access_policy,
        env=ACCESS_ENV,
        redaction_keys=REDACTION_KEYS,
    )
    catalog = Catalog()
    for dataset in snapshot["datasets"]:
        asset = DataAssetRef(
            name=str(dataset["id"]),
            owner=str(dataset.get("owner") or "unknown"),
        )
        entry = CatalogEntry(
            asset=asset,
            schema=dataset.get("schema"),
            metadata={
                "tier": dataset.get("tier"),
                "classification": dataset.get("classification"),
            },
        )
        catalog.register(entry)

    lineage = LineageGraph()
    for edge in snapshot["lineage"]:
        lineage.add(edge["from"], edge["to"], metadata={"pipeline": spec.name})

    datahub_payloads = [
        build_datahub_catalog_payload(entry, platform=DATAHUB_PLATFORM, env=DATAHUB_ENV)
        for entry in catalog.list_entries()
    ]

    gold_only = filter_data_map_snapshot(snapshot, tier=CATALOG_TIER)
    run_event = openlineage_run_event(
        "COMPLETE",
        run_id=RUN_ID,
        job_name=spec.name,
        inputs=LINEAGE_INPUTS,
        outputs=LINEAGE_OUTPUTS,
        ir_envelope=ir_envelope,
    )

    return {
        "name": spec.name,
        "bi_contract": bi_contract,
        "data_api_contract": data_api_contract,
        "catalog_entries": len(catalog.list_entries()),
        "lineage_edges": len(lineage.edges()),
        "datasets": len(snapshot["datasets"]),
        "gold_datasets": len(gold_only),
        "data_map_index_size": len(data_map_index),
        "data_map_search_count": len(data_map_search),
        "data_map_view": data_map_view.view,
        "data_map_events": data_map_view.events,
        "datahub_payloads": datahub_payloads,
        "openlineage": run_event,
    }


def _build_catalog_governance_payload_summary() -> dict[str, object]:
    """Build the catalog governance payload summary."""
    payload = _build_catalog_governance_payload()
    payload["example_subject"] = "catalog_governance"
    return payload
