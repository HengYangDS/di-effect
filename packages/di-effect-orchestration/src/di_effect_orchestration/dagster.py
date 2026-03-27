"""Minimal Dagster adapter for di-effect orchestration exports.

Responsibility: Adapt minimal Dagster adapter for di-effect orchestration exports.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.adapters import ADAPTER_KIND_ORCHESTRATION
from di_effect_orchestration.adapters import CAP_ASSETS
from di_effect_orchestration.adapters import CAP_EXPORT
from di_effect_orchestration.adapters import CAP_POLICY_MAPPING
from di_effect_orchestration.adapters import CAP_RUNTIME_CONTEXT
from di_effect_orchestration.adapters import CAP_VALIDATE
from di_effect_orchestration.adapters import AdapterManifest
from di_effect_orchestration.export import base_task_payload
from di_effect_orchestration.export import build_export_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DagsterAdapter',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class DagsterAdapter:
    """Dagster adapter with deterministic export and metadata validation.

    Attributes:
        registry (MetadataRegistry): Metadata registry used for validation and export.
        defaults (Mapping[str, object]): Default export metadata applied to payloads.
        export_format (str): Default export format name.
    """

    registry: MetadataRegistry = attrs.field(default=DEFAULT_METADATA_REGISTRY)
    defaults: Mapping[str, object] = attrs.field(factory=dict)
    export_format: str = 'dict'

    def validate(
        self,
        spec: PipelineSpec,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        """Validate a pipeline spec for Dagster export.

        Args:
            spec (PipelineSpec): Pipeline specification.
            strict (bool): Whether to treat warnings as errors.
            profile (Optional[str]): Optional metadata profile name.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            list: Validation issues.
        """
        return spec.validate(
            registry=self.registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )

    def manifest(self) -> AdapterManifest:
        """Return adapter manifest metadata.

        Returns:
            AdapterManifest: Adapter manifest metadata.
        """
        return AdapterManifest(
            name='dagster',
            adapter_type=ADAPTER_KIND_ORCHESTRATION,
            export_formats=('dict',),
            capabilities=(
                CAP_EXPORT,
                CAP_VALIDATE,
                CAP_POLICY_MAPPING,
                CAP_RUNTIME_CONTEXT,
                CAP_ASSETS,
            ),
        )

    def export(
        self,
        spec: PipelineSpec,
        context: Optional[AdapterContext] = None,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
        export_format: Optional[str] = None,
        policy_engine: Optional[PolicyEngine] = None,
    ) -> Mapping[str, object]:
        """Export a pipeline spec into Dagster artifacts.

        Args:
            spec (PipelineSpec): Pipeline specification.
            context (Optional[AdapterContext]): Optional adapter context.
            strict (bool): Whether to treat warnings as errors.
            profile (Optional[str]): Optional metadata profile name.
            export_format (Optional[str]): Export format override.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            Mapping[str, object]: Export payload mapping.

        Raises:
            ValueError: If an unsupported export format is requested.
        """
        payload = dict(
            build_export_payload(
                spec,
                context,
                registry=self.registry,
                defaults=self.defaults,
                strict=strict,
                profile=profile,
                policy_engine=policy_engine,
                step_exporter=_export_step,
            )
        )

        pipeline_metadata = cast(Mapping[str, object], payload['pipeline_metadata'])
        pipeline_policy = _map_dagster_policy(pipeline_metadata)
        if pipeline_policy:
            payload['pipeline_policy'] = pipeline_policy

        fmt = export_format or self.export_format
        if fmt != 'dict':
            raise ValueError('DagsterAdapter export_format supports only dict outputs')
        return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _partition_tag(metadata: Mapping[str, object]) -> Optional[str]:
    """Return the Dagster partition tag for metadata.

    Args:
        metadata (Mapping[str, object]): Pipeline or step metadata payload.

    Returns:
        Optional[str]: Partition tag string, or None when metadata does not define one.
    """
    key = metadata.get('partition.key')
    granularity = metadata.get('partition.granularity')
    if key and granularity:
        return f'{key}:{granularity}'
    if key:
        return str(key)
    if granularity:
        return str(granularity)
    return None


def _map_dagster_policy(metadata: Mapping[str, object]) -> dict:
    """Map metadata into Dagster policy fields.

    Args:
        metadata (Mapping[str, object]): Pipeline or step metadata payload.

    Returns:
        dict: Dagster policy mapping derived from the metadata.
    """
    mapped: Dict[str, object] = {}
    tags: Dict[str, object] = {}
    if 'resource.queue' in metadata:
        tags['resource.queue'] = metadata['resource.queue']
    if 'release.version' in metadata:
        tags['release.version'] = metadata['release.version']
    partition = _partition_tag(metadata)
    if partition:
        tags['partition'] = partition
    if tags:
        mapped['run_tags'] = tags
    if 'resource.concurrency' in metadata:
        mapped['max_concurrency'] = metadata['resource.concurrency']
    if 'sla.max_duration_s' in metadata:
        mapped['sla_s'] = metadata['sla.max_duration_s']
    if 'backfill.max_runs' in metadata and 'resource.concurrency' not in metadata:
        mapped['max_concurrency'] = metadata['backfill.max_runs']
    return mapped


def _export_step(step: StepSpec, metadata: Mapping[str, object]) -> dict:
    """Build an exported Dagster step payload.

    Args:
        step (StepSpec): Pipeline step specification.
        metadata (Mapping[str, object]): Resolved step metadata payload.

    Returns:
        dict: Exported Dagster step payload.
    """
    payload = base_task_payload(step, metadata)
    payload['policy'] = _map_dagster_policy(metadata)
    payload['assets'] = {
        'inputs': step.inputs,
        'outputs': step.outputs,
    }
    return payload
