"""IR runtime helpers.

Responsibility: Resolve IR mode and emit IR artifacts.
Usage: Use to drive IR emission during pipeline compilation.
Boundary: Writes local CAS artifacts only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.ir.cas import write_cas_json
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
]

# ============================================================================
# Public API
# ============================================================================


def emit_pipeline_ir(
    spec: PipelineSpec,
    *,
    registry: Optional[MetadataRegistry] = None,
    profile: Optional[str] = 'base',
    cas_root: Optional[str] = None,
    extra: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Emit pipeline IR artifacts and audit envelope.

    Args:
        spec (PipelineSpec): Pipeline spec to encode.
        registry (Optional[MetadataRegistry]): Optional metadata registry override.
        profile (Optional[str]): Policy profile name.
        cas_root (Optional[str]): Optional CAS root override.
        extra (Optional[Mapping[str, object]]): Extra envelope fields.

    Returns:
        Mapping[str, object]: Payload, CAS metadata, and envelope mappings.
    """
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
        extra=extra,
    )
    return {
        'payload': payload,
        'cas': cas,
        'query_logical': {'payload': query_payload, 'cas': query_cas} if query_payload else None,
        'envelope': envelope,
    }
