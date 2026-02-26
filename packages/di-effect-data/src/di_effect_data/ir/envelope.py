"""Audit envelope helpers for IR artifacts.

Responsibility: Build audit envelopes for IR emissions.
Usage: Use when attaching IR hashes to governance payloads.
Boundary: No IO or emission side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_ir_envelope',
]

# ============================================================================
# Public API
# ============================================================================


def build_ir_envelope(
    spec: PipelineSpec,
    *,
    pipeline_hash: str,
    query_logical_hash: Optional[str] = None,
    query_physical_hash: Optional[str] = None,
    engine_target: Optional[str] = None,
    engine_version: Optional[str] = None,
    profile: Optional[str] = 'base',
    registry: Optional[MetadataRegistry] = None,
    ir_mode: Optional[str] = None,
    extra: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Build an IR audit envelope payload.

    Args:
        spec (PipelineSpec): Pipeline spec for contextual fields.
        pipeline_hash (str): Hash of the pipeline IR artifact.
        query_logical_hash (Optional[str]): Optional logical query IR hash.
        query_physical_hash (Optional[str]): Optional physical query IR hash.
        engine_target (Optional[str]): Optional engine identifier.
        engine_version (Optional[str]): Optional engine version.
        profile (Optional[str]): Policy validation profile name.
        registry (Optional[MetadataRegistry]): Optional metadata registry override.
        ir_mode (Optional[str]): Optional IR mode (legacy/shadow/ir_first).
        extra (Optional[Mapping[str, object]]): Optional extra fields to merge.

    Returns:
        Mapping[str, object]: Mapping with required audit envelope fields.
    """
    registry = registry or DEFAULT_METADATA_REGISTRY
    payload: Dict[str, object] = {
        'pipeline.ir.hash': normalize_non_empty_str(pipeline_hash, field='pipeline.ir.hash'),
        'policy.profile': normalize_non_empty_str(profile or 'base', field='policy.profile'),
        'policy.registry.version': normalize_non_empty_str(
            registry.version, field='policy.registry.version'
        ),
    }
    release_version = spec.metadata.get('release.version') if spec.metadata else None
    if release_version is not None:
        payload['release.version'] = str(release_version)
    if spec.run_context is not None:
        payload['run_id'] = spec.run_context.run_id
    if query_logical_hash is not None:
        payload['query.ir.logical.hash'] = normalize_non_empty_str(
            query_logical_hash, field='query.ir.logical.hash'
        )
    if query_physical_hash is not None:
        payload['query.ir.physical.hash'] = normalize_non_empty_str(
            query_physical_hash, field='query.ir.physical.hash'
        )
    if engine_target is not None:
        payload['engine.target'] = normalize_non_empty_str(engine_target, field='engine.target')
    if engine_version is not None:
        payload['engine.version'] = normalize_non_empty_str(engine_version, field='engine.version')
    if ir_mode is not None:
        payload['ir.mode'] = normalize_non_empty_str(ir_mode, field='ir.mode')
    if extra:
        payload.update(dict(extra))
    return payload
