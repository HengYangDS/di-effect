"""Logical query-IR construction helpers.

Responsibility: Build canonical logical query-IR payloads for relational steps.
Usage: Use when emitting logical query IR artifacts for audit and replay.
Boundary: No SQL-resource loading side effects beyond delegated helper calls.

The payload's format, `sql.steps`, names what it carries: each SQL step's resource reference,
dialect, mode, parameters and SQL text. A Substrait logical plan would join as a format of its own
beside this one; none is built.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_adapters.database.sql.keys import SQL_PARAMS
from di_effect_data.artifacts.code.hashing import compute_hash_text
from di_effect_data.ir.query.loading import load_query_sql_text
from di_effect_data.ir.storage.canonical import canonicalize_value
from di_effect_data.ir.storage.constants import QUERY_IR_FORMAT
from di_effect_data.ir.storage.constants import QUERY_IR_SCHEMA_VERSION
from di_effect_data.metadata.keys.resource import RESOURCE_CID
from di_effect_data.metadata.keys.resource import RESOURCE_PACK
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_SQL
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Public API
# ============================================================================


def build_query_logical_ir(spec: PipelineSpec) -> Mapping[str, object] | None:
    """Build a canonical logical query IR payload."""
    steps = []
    for step in spec.ordered_steps():
        entry = _sql_step_payload(step)
        if entry:
            steps.append(entry)

    if not steps:
        return None

    payload: dict[str, object] = {
        "schema_version": QUERY_IR_SCHEMA_VERSION,
        "format": QUERY_IR_FORMAT,
        "steps": steps,
    }
    return cast("Mapping[str, object]", canonicalize_value(payload))


# ============================================================================
# Private Helpers
# ============================================================================


def _sql_step_payload(step: StepSpec) -> Mapping[str, object] | None:
    meta = step.metadata or {}
    if meta.get(RESOURCE_TYPE) != RESOURCE_TYPE_SQL:
        return None

    payload: dict[str, object] = {
        "step": step.name,
    }

    resource_uri = _text(meta.get(RESOURCE_URI))
    if resource_uri:
        payload["resource.uri"] = resource_uri

    resource_pack = _text(meta.get(RESOURCE_PACK))
    if resource_pack:
        payload["resource.pack"] = resource_pack

    resource_cid = _text(meta.get(RESOURCE_CID))
    if resource_cid:
        payload["resource.cid"] = resource_cid

    dialect = _text(meta.get(SQL_DIALECT))
    if dialect:
        payload["sql.dialect"] = dialect

    mode = _text(meta.get(SQL_MODE))
    if mode:
        payload["sql.mode"] = mode

    params = meta.get(SQL_PARAMS)
    if isinstance(params, Mapping):
        payload["sql.params"] = canonicalize_value(params)

    sql_text = load_query_sql_text(resource_uri)
    if sql_text:
        payload["sql.text.hash"] = compute_hash_text(sql_text)
        payload["sql.text"] = sql_text

    return payload


def _text(value: object) -> str | None:
    """Return a metadata value as text; specs normalize values where they enter."""
    if value is None:
        return None
    return str(value)
