"""Audit envelope helpers for IR artifacts.

Responsibility: Build audit envelopes for IR emissions.
Usage: Use when attaching IR hashes to governance payloads.
Boundary: No IO or emission side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Public API
# ============================================================================


def build_ir_envelope(
    spec: PipelineSpec,
    *,
    pipeline_hash: str,
    query_logical_hash: str | None = None,
    profile: str | None = "base",
    registry: MetadataRegistry | None = None,
) -> Mapping[str, object]:
    """Build the audit envelope of one emission from its stored hashes and the registry."""
    registry = registry or DEFAULT_METADATA_REGISTRY
    payload: dict[str, object] = {
        "pipeline.ir.hash": normalize_non_empty_str(pipeline_hash, field="pipeline.ir.hash"),
        "policy.profile": normalize_non_empty_str(profile or "base", field="policy.profile"),
        "policy.registry.version": normalize_non_empty_str(
            registry.version, field="policy.registry.version"
        ),
    }
    release_version = spec.metadata.get("release.version") if spec.metadata else None
    if release_version is not None:
        payload["release.version"] = str(release_version)
    if spec.run_context is not None:
        payload["run_id"] = spec.run_context.run_id
    if query_logical_hash is not None:
        payload["query.ir.logical.hash"] = normalize_non_empty_str(
            query_logical_hash, field="query.ir.logical.hash"
        )
    return payload
