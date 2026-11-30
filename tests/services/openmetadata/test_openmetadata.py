"""Service tests of the OpenMetadata catalog and lineage code against a real 2.1.1 server."""

# ============================================================================
# Imports
# ============================================================================

import base64
import uuid

import httpx
from openlineage.client import OpenLineageClient
from openlineage.client.transport.http import ApiKeyTokenProvider
from openlineage.client.transport.http import HttpConfig
from openlineage.client.transport.http import HttpTransport

from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.catalog.openmetadata import openmetadata_client
from di_effect_governance.catalog.openmetadata import register_openmetadata_table
from di_effect_governance.lineage.openlineage import emit_openlineage_event
from di_effect_governance.lineage.openlineage import openlineage_dataset
from di_effect_governance.lineage.openlineage import openlineage_namespace
from di_effect_governance.lineage.openlineage import openlineage_run_event
from tests.services.openmetadata.conftest import DATABASE
from tests.services.openmetadata.conftest import OWNER
from tests.services.openmetadata.conftest import SCHEMA
from tests.services.openmetadata.conftest import SCHEMA_FQN
from tests.services.openmetadata.conftest import OpenMetadataCatalog

# ============================================================================
# Test Data
# ============================================================================

FIELDS = [{"name": "id", "type": "bigint"}, {"name": "note", "type": "string"}]
NAMESPACE = openlineage_namespace("mysql", "mysql:3306")

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(name: str) -> CatalogEntry:
    return CatalogEntry(
        asset=DataAssetRef(name=name, owner=OWNER, tags=("Region.cn",)),
        description="Service test table.",
        schema={"fields": FIELDS},
        metadata={"tier": "gold", "domain": "Finance"},
    )


def _table(catalog: OpenMetadataCatalog, name: str) -> dict:
    with openmetadata_client(catalog.url, catalog.bot_token) as client:
        return dict(register_openmetadata_table(client, _entry(name), schema_fqn=SCHEMA_FQN))


def _bot(catalog: OpenMetadataCatalog) -> httpx.Client:
    return httpx.Client(
        base_url=f"{catalog.url}/api",
        headers={"Authorization": f"Bearer {catalog.bot_token}"},
        timeout=60,
    )


# ============================================================================
# Tests
# ============================================================================


def test_a_table_reads_back_with_its_columns_owner_tags_tier_and_domain(
    openmetadata: OpenMetadataCatalog,
) -> None:
    name = f"orders_{uuid.uuid4().hex[:8]}"

    created = _table(openmetadata, name)

    assert created["fullyQualifiedName"] == f"{SCHEMA_FQN}.{name}"
    with _bot(openmetadata) as bot:
        response = bot.get(
            f"/v1/tables/name/{SCHEMA_FQN}.{name}",
            params={"fields": "columns,owners,tags,domains"},
        )
    table = response.raise_for_status().json()
    assert [(c["name"], c["dataType"]) for c in table["columns"]] == [
        ("id", "BIGINT"),
        ("note", "STRING"),
    ]
    assert [owner["name"] for owner in table["owners"]] == [OWNER]
    assert sorted(tag["tagFQN"] for tag in table["tags"]) == ["Region.cn", "Tier.Tier1"]
    assert [domain["fullyQualifiedName"] for domain in table["domains"]] == ["Finance"]


def test_a_complete_event_with_column_lineage_becomes_an_edge(
    openmetadata: OpenMetadataCatalog,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    source, target = f"raw_{suffix}", f"curated_{suffix}"
    _table(openmetadata, source)
    _table(openmetadata, target)
    source_name = f"{DATABASE}.{SCHEMA}.{source}"
    event = openlineage_run_event(
        "COMPLETE",
        run_id=str(uuid.uuid4()),
        job_name=f"service_test.{target}",
        inputs=[openlineage_dataset(NAMESPACE, source_name, fields=FIELDS)],
        outputs=[
            openlineage_dataset(
                NAMESPACE,
                f"{DATABASE}.{SCHEMA}.{target}",
                fields=FIELDS,
                column_lineage={"id": [(NAMESPACE, source_name, "id")]},
            )
        ],
    )
    transport = HttpTransport(
        HttpConfig(
            url=openmetadata.url,
            endpoint="api/v1/openlineage/lineage",
            timeout=60,
            auth=ApiKeyTokenProvider({"apiKey": openmetadata.bot_token}),
        )
    )

    emit_openlineage_event(event, client=OpenLineageClient(transport=transport))

    with _bot(openmetadata) as bot:
        response = bot.get(
            f"/v1/lineage/table/name/{SCHEMA_FQN}.{target}",
            params={"upstreamDepth": 1, "downstreamDepth": 0},
        )
    lineage = response.raise_for_status().json()
    upstream = {node["id"]: node["fullyQualifiedName"] for node in lineage["nodes"]}
    assert [upstream[edge["fromEntity"]] for edge in lineage["upstreamEdges"]] == [
        f"{SCHEMA_FQN}.{source}"
    ]


def test_a_person_without_a_role_is_refused_the_table_the_bot_reads(
    openmetadata: OpenMetadataCatalog,
) -> None:
    name = f"private_{uuid.uuid4().hex[:8]}"
    _table(openmetadata, name)
    path = f"/v1/tables/name/{SCHEMA_FQN}.{name}"
    with httpx.Client(base_url=f"{openmetadata.url}/api", timeout=60) as anonymous:
        login = anonymous.post(
            "/v1/users/login",
            json={
                "email": openmetadata.reader_email,
                "password": base64.b64encode(openmetadata.reader_password.encode()).decode(),
            },
        )
    token = login.raise_for_status().json()["accessToken"]

    with httpx.Client(
        base_url=f"{openmetadata.url}/api",
        headers={"Authorization": f"Bearer {token}"},
        timeout=60,
    ) as reader:
        refused = reader.get(path)
    with _bot(openmetadata) as bot:
        read = bot.get(path)

    assert refused.status_code == httpx.codes.FORBIDDEN
    assert read.status_code == httpx.codes.OK
