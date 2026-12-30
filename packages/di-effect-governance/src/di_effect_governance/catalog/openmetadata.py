"""OpenMetadata table registration over the server's REST interface.

Responsibility: build the create-table request that OpenMetadata documents from a catalog entry, and
register it on a server with a bot token.
Usage: import when a governance workflow registers tables in OpenMetadata.
Boundary: tables under a schema that exists; no service, database, schema, classification or domain
is created, and no access rule is read or evaluated.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import TYPE_CHECKING
from urllib.parse import quote

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_governance.catalog.core import CatalogEntry
from di_effect_governance.runtime.integrations.dependencies import require_governance_dependency
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OPENMETADATA

if TYPE_CHECKING:
    import httpx

# ============================================================================
# Types and Constants
# ============================================================================

# The kit's column types and the OpenMetadata `dataType` that each becomes.
OPENMETADATA_DATA_TYPES: Mapping[str, str] = {
    "int": "INT",
    "bigint": "BIGINT",
    "double": "DOUBLE",
    "decimal": "DECIMAL",
    "string": "STRING",
    "boolean": "BOOLEAN",
    "date": "DATE",
    "timestamp": "TIMESTAMP",
}

# The kit's tier names and OpenMetadata's tier tags (DR-0051, item 9).
OPENMETADATA_TIER_TAGS: Mapping[str, str] = {
    "gold": "Tier.Tier1",
    "silver": "Tier.Tier2",
    "bronze": "Tier.Tier3",
}

_OWNER_LOOKUPS = (("user", "/v1/users/name/"), ("team", "/v1/teams/name/"))
# Attributes cross to OpenMetadata; rules do not (DR-0051 item 4).
_RULE_KEYS = ("rules", "rule", "policy", "policies", "conditions", "obligations")
_HTTP_ERROR = 400
_NOT_FOUND = 404

# ============================================================================
# Public API
# ============================================================================


def openmetadata_table_fqn(
    service: str,
    database: str,
    schema: str,
    table: str,
) -> str:
    """Return an OpenMetadata table fully-qualified name."""
    parts = (
        normalize_non_empty_str(service, field="service"),
        normalize_non_empty_str(database, field="database"),
        normalize_non_empty_str(schema, field="schema"),
        normalize_non_empty_str(table, field="table"),
    )
    return ".".join(parts)


def openmetadata_client(host: str, token: str, *, timeout: float = 30.0) -> httpx.Client:
    """Return an HTTP client for the server at `host` with a bot token; the caller closes it."""
    httpx = require_governance_dependency(INTEGRATION_OPENMETADATA, feature="openmetadata_client")
    base = normalize_non_empty_str(host, field="host").rstrip("/")
    bearer = normalize_non_empty_str(token, field="token")
    return httpx.Client(
        base_url=f"{base}/api",
        headers={"Authorization": f"Bearer {bearer}"},
        timeout=timeout,
    )


def build_openmetadata_table_request(
    entry: CatalogEntry,
    *,
    schema_fqn: str,
    owners: Sequence[Mapping[str, str]] = (),
) -> dict[str, object]:
    """Return the create-table request of one catalog entry; `owners` are entity references."""
    folded = {str(key).strip().casefold() for key in entry.metadata}
    rule_keys = [key for key in _RULE_KEYS if key in folded]
    if rule_keys:
        raise ValueError(
            f"OpenMetadata projection carries attributes, not rules: metadata has {rule_keys[0]!r}"
        )
    request: dict[str, object] = {
        "name": normalize_non_empty_str(entry.asset.name, field="asset"),
        "databaseSchema": normalize_non_empty_str(schema_fqn, field="schema_fqn"),
        "columns": _columns(entry),
    }
    if entry.description:
        request["description"] = entry.description
    if owners:
        request["owners"] = [dict(owner) for owner in owners]
    tags = [_tag_label(tag) for tag in entry.asset.tags]
    tier = entry.metadata.get("tier")
    if tier is not None:
        tags.append(_tag_label(_tier_tag(tier)))
    if tags:
        request["tags"] = tags
    domain = entry.metadata.get("domain")
    if domain is not None:
        request["domains"] = [normalize_non_empty_str(str(domain), field="domain")]
    return request


def register_openmetadata_table(
    client: httpx.Client,
    entry: CatalogEntry,
    *,
    schema_fqn: str,
) -> Mapping[str, object]:
    """Create or update the entry's table on the server and return the server's table."""
    owner = entry.asset.owner
    owners = (_owner_reference(client, owner),) if owner else ()
    request = build_openmetadata_table_request(entry, schema_fqn=schema_fqn, owners=owners)
    return openmetadata_answer(client.put("/v1/tables", json=request))


# ============================================================================
# Private Helpers
# ============================================================================


def _columns(entry: CatalogEntry) -> list[dict[str, str]]:
    """Return the entry's typed fields as OpenMetadata columns."""
    fields = (entry.schema or {}).get("fields")
    if not fields:
        message = f"catalog entry {entry.asset.name!r} has no typed fields for its columns"
        raise ValueError(message)
    columns = []
    for field in fields:
        name = normalize_non_empty_str(str(field.get("name", "")), field="field name")
        kind = str(field.get("type", "")).strip().lower()
        if kind not in OPENMETADATA_DATA_TYPES:
            known = ", ".join(OPENMETADATA_DATA_TYPES)
            message = f"column {name!r} has type {kind or None!r}; known types: {known}"
            raise ValueError(message)
        columns.append({"name": name, "dataType": OPENMETADATA_DATA_TYPES[kind]})
    return columns


def _tier_tag(tier: object) -> str:
    """Return the OpenMetadata tier tag of a kit tier name."""
    name = str(tier).strip().lower()
    if name not in OPENMETADATA_TIER_TAGS:
        known = ", ".join(OPENMETADATA_TIER_TAGS)
        message = f"tier {tier!r} has no OpenMetadata tier tag; known tiers: {known}"
        raise ValueError(message)
    return OPENMETADATA_TIER_TAGS[name]


def _tag_label(tag_fqn: str) -> dict[str, str]:
    """Return a manual, confirmed tag label of a classification tag."""
    return {
        "tagFQN": normalize_non_empty_str(tag_fqn, field="tag"),
        "labelType": "Manual",
        "source": "Classification",
        "state": "Confirmed",
    }


def _owner_reference(client: httpx.Client, name: str) -> dict[str, str]:
    """Return the entity reference of a user, or else a team, of that name."""
    for kind, path in _OWNER_LOOKUPS:
        response = client.get(path + quote(name, safe=""))
        if response.status_code == _NOT_FOUND:
            continue
        found = openmetadata_answer(response)
        return {"id": str(found["id"]), "type": kind}
    message = f"OpenMetadata has no user or team named {name!r}"
    raise ValueError(message)


def openmetadata_answer(response: httpx.Response) -> Mapping[str, object]:
    """Return a response's JSON object, or raise with the server's message."""
    if response.status_code >= _HTTP_ERROR:
        request = response.request
        message = (
            f"OpenMetadata answered {response.status_code} to {request.method} {request.url.path}: "
            f"{_server_message(response)}"
        )
        raise RuntimeError(message)
    if not response.content:
        return {}
    body = response.json()
    if not isinstance(body, Mapping):
        request = response.request
        message = f"OpenMetadata answered {request.method} {request.url.path} with no JSON object"
        raise TypeError(message)
    return body


def _server_message(response: httpx.Response) -> str:
    """Return the `message` of an error body, or the start of the body when it has none."""
    try:
        body = response.json()
    except ValueError:
        return response.text[:200]
    if isinstance(body, Mapping) and "message" in body:
        return str(body["message"])
    return response.text[:200]
