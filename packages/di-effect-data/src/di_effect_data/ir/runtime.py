"""IR runtime helpers.

Responsibility: Resolve IR mode and emit IR artifacts.
Usage: Use to drive IR emission during pipeline compilation.
Boundary: Writes local CAS artifacts only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Mapping
from typing import Optional

from di_effect_data.ir.cas import write_cas_json
from di_effect_data.ir.constants import IR_MODE_ENV
from di_effect_data.ir.envelope import build_ir_envelope
from di_effect_data.ir.pipeline import build_pipeline_ir
from di_effect_data.ir.query import build_query_logical_ir
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_pipeline_ir',
    'get_ir_mode',
    'should_emit_ir',
]

# ============================================================================
# Types and Constants
# ============================================================================

_IR_MODES = ('legacy', 'shadow', 'ir_first')
_IR_EMIT_MODES = ('shadow', 'ir_first')

# ============================================================================
# Public API
# ============================================================================


def get_ir_mode(env_value: Optional[str] = None) -> str:
    """Return the configured IR mode.

    Args:
        env_value (Optional[str]): Optional override for DI_EFFECT_IR_MODE.

    Returns:
        str: Normalized IR mode.
    """
    raw = env_value if env_value is not None else os.getenv(IR_MODE_ENV)
    return _normalize_ir_mode(raw)


def should_emit_ir(mode: Optional[str] = None) -> bool:
    """Return True when IR emission should occur.

    Args:
        mode (Optional[str]): Optional IR mode override.

    Returns:
        bool: True when IR artifacts should be emitted.
    """
    resolved = get_ir_mode(mode) if mode is not None else get_ir_mode()
    return resolved in _IR_EMIT_MODES


def emit_pipeline_ir(
    spec: PipelineSpec,
    *,
    registry: Optional[MetadataRegistry] = None,
    profile: Optional[str] = 'base',
    ir_mode: Optional[str] = None,
    cas_root: Optional[str] = None,
    extra: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Emit pipeline IR artifacts and audit envelope.

    Args:
        spec (PipelineSpec): Pipeline spec to encode.
        registry (Optional[MetadataRegistry]): Optional metadata registry override.
        profile (Optional[str]): Policy profile name.
        ir_mode (Optional[str]): Optional IR mode override.
        cas_root (Optional[str]): Optional CAS root override.
        extra (Optional[Mapping[str, object]]): Extra envelope fields.

    Returns:
        Mapping[str, object]: Payload, CAS metadata, and envelope mappings.
    """
    resolved_mode = get_ir_mode(ir_mode)
    payload = build_pipeline_ir(spec)
    cas = write_cas_json('pipeline-ir', payload, root=cas_root)
    query_payload = build_query_logical_ir(spec)
    query_cas = None
    if query_payload:
        query_cas = write_cas_json('query-ir-logical', query_payload, root=cas_root)
    envelope = build_ir_envelope(
        spec,
        pipeline_hash=str(cas['hash']),
        query_logical_hash=str(query_cas['hash']) if query_cas else None,
        profile=profile,
        registry=registry,
        ir_mode=resolved_mode,
        extra=extra,
    )
    return {
        'payload': payload,
        'cas': cas,
        'query_logical': {'payload': query_payload, 'cas': query_cas} if query_payload else None,
        'envelope': envelope,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_ir_mode(value: Optional[object]) -> str:
    """Normalize IR mode strings.

    Args:
        value (Optional[object]): Raw IR mode value.

    Returns:
        str: Normalized IR mode.
    """
    if value is None:
        return 'legacy'
    text = str(value).strip().lower()
    if not text:
        return 'legacy'
    text = text.replace('-', '_').replace(' ', '_')
    if text == 'irfirst':
        text = 'ir_first'
    if text not in _IR_MODES:
        return 'legacy'
    return text
