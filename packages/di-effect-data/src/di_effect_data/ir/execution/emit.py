"""IR emission helpers.

Responsibility: Emit IR artifacts and envelopes for compiled pipelines.
Usage: Use to drive IR emission during pipeline compilation.
Boundary: Writes local CAS artifacts only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.ir.query.logical import build_query_logical_ir
from di_effect_data.ir.storage.cas import write_cas_json
from di_effect_data.ir.translation.envelope import build_ir_envelope
from di_effect_data.ir.translation.pipeline import build_pipeline_ir
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec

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
    """Emit pipeline IR artifacts and audit envelope."""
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
