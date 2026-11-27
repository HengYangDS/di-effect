"""Service test of the OpenLineage emitter: its run event through the real client into Marquez."""

# ============================================================================
# Imports
# ============================================================================

import uuid

import httpx
import pytest

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.lineage.openlineage import emit_openlineage_event
from di_effect_governance.lineage.openlineage import openlineage_run_event

# ============================================================================
# Tests
# ============================================================================


def test_run_event_built_by_the_product_reaches_marquez(
    marquez_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The emitter builds the SDK's client itself; that client reads its endpoint from here.
    monkeypatch.setenv("OPENLINEAGE_URL", marquez_url)
    namespace = f"services-{uuid.uuid4().hex[:8]}"
    run_id = str(uuid.uuid4())
    event = openlineage_run_event(
        "COMPLETE",
        run_id=run_id,
        job_name="round_trip",
        job_namespace=namespace,
        dataset_namespace=namespace,
        inputs=[DataAssetRef(name="raw.orders")],
        outputs=["curated.orders"],
        ir_envelope={"pipeline.ir.hash": "sha256:abc"},
    )

    assert emit_openlineage_event(event) == event

    job = httpx.get(f"{marquez_url}/api/v1/namespaces/{namespace}/jobs/round_trip", timeout=30)
    assert job.status_code == 200
    payload = job.json()
    latest_run = payload["latestRun"]
    assert (latest_run["id"], latest_run["state"]) == (run_id, "COMPLETED")
    assert latest_run["facets"]["ir"]["pipeline.ir.hash"] == "sha256:abc"
    assert [(item["namespace"], item["name"]) for item in payload["inputs"]] == [
        (namespace, "raw.orders")
    ]
    assert [(item["namespace"], item["name"]) for item in payload["outputs"]] == [
        (namespace, "curated.orders")
    ]
