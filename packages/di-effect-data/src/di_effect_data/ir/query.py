"""Query IR helpers.

Responsibility: Build canonical query IR payloads for relational steps.
Usage: Use when emitting query IR artifacts for audit and replay.
Boundary: No execution or orchestration side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.serde.core import safe_encode
from di_effect_data.ir.constants import QUERY_IR_SCHEMA_VERSION
from di_effect_data.metadata_keys import RESOURCE_CID
from di_effect_data.metadata_keys import RESOURCE_PACK
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.script_registry import compute_hash_text
from di_effect_stdlib.resources import resolve_resource_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_query_logical_ir',
]

# ============================================================================
# Public API
# ============================================================================


def build_query_logical_ir(spec: PipelineSpec) -> Optional[Mapping[str, object]]:
    """Build a canonical logical query IR payload.

    Args:
        spec (PipelineSpec): Pipeline specification.

    Returns:
        Optional[Mapping[str, object]]: Canonical mapping for serialization and hashing.
    """
    steps = []
    for step in spec.ordered_steps():
        entry = _sql_step_payload(step)
        if entry:
            steps.append(entry)

    if not steps:
        return None

    payload: Dict[str, object] = {
        'schema_version': QUERY_IR_SCHEMA_VERSION,
        'format': 'substrait.logical.placeholder',
        'steps': steps,
    }
    return _canonicalize_value(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _sql_step_payload(step: StepSpec) -> Optional[Mapping[str, object]]:
    meta = step.metadata or {}
    if meta.get(RESOURCE_TYPE) != 'sql':
        return None

    payload: Dict[str, object] = {
        'step': step.name,
    }

    resource_uri = _normalize_optional_str(meta.get(RESOURCE_URI))
    if resource_uri:
        payload['resource.uri'] = resource_uri

    resource_pack = _normalize_optional_str(meta.get(RESOURCE_PACK))
    if resource_pack:
        payload['resource.pack'] = resource_pack

    resource_cid = _normalize_optional_str(meta.get(RESOURCE_CID))
    if resource_cid:
        payload['resource.cid'] = resource_cid

    dialect = _normalize_optional_str(meta.get(SQL_DIALECT))
    if dialect:
        payload['sql.dialect'] = dialect

    mode = _normalize_optional_str(meta.get(SQL_MODE))
    if mode:
        payload['sql.mode'] = mode

    params = meta.get(SQL_PARAMS)
    if isinstance(params, Mapping):
        payload['sql.params'] = _canonicalize_value(params)

    sql_text = _load_sql_text(resource_uri)
    if sql_text:
        payload['sql.text.hash'] = compute_hash_text(sql_text)
        payload['sql.text'] = sql_text

    return payload


def _load_sql_text(resource_uri: Optional[str]) -> Optional[str]:
    if not resource_uri:
        return None
    try:
        resolved = resolve_resource_path(resource_uri)
    except Exception:
        return None
    try:
        return Path(resolved).read_text(encoding='utf-8')
    except OSError:
        return None


def _normalize_optional_str(value: object) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _canonicalize_value(value: Any) -> Any:
    to_dict = getattr(value, 'to_dict', None)
    if callable(to_dict):
        try:
            return _canonicalize_value(to_dict())
        except Exception:
            pass
    encoded = safe_encode(value)
    if isinstance(encoded, Mapping):
        return _canonicalize_mapping(encoded)
    if isinstance(encoded, (list, tuple)):
        return [_canonicalize_value(item) for item in encoded]
    if isinstance(encoded, set):
        return _canonicalize_sequence(sorted(encoded, key=_sort_key))
    return encoded


def _canonicalize_mapping(value: Mapping[object, object]) -> Dict[str, object]:
    payload: Dict[str, object] = {}
    for key in sorted(value.keys(), key=_sort_key):
        payload[str(key)] = _canonicalize_value(value[key])
    return payload


def _canonicalize_sequence(value: Sequence[object]) -> Sequence[object]:
    return [_canonicalize_value(item) for item in value]


def _sort_key(value: object) -> Tuple[str, str]:
    return (str(type(value).__name__), str(value))
