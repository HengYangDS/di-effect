"""Contract test helpers for orchestration adapters.

Responsibility: Define contract test helpers for orchestration adapters.
Usage: Use to bridge external systems into di-effect.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.adapters import CAP_EXPORT
from di_effect_orchestration.adapters import CAP_VALIDATE
from di_effect_orchestration.adapters import AdapterManifest
from di_effect_orchestration.adapters import OrchestrationAdapter

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'assert_manifest',
    'assert_export_payload',
    'assert_export_deterministic',
    'assert_export_format_errors',
]

# ============================================================================
# Types and Constants
# ============================================================================

_EXPORT_KEYS = (
    'name',
    'order',
    'edges',
    'pipeline_metadata',
    'tasks',
    'context',
    'issues',
)

# ============================================================================
# Public API
# ============================================================================


def assert_manifest(
    adapter: OrchestrationAdapter,
    *,
    require_capabilities: Optional[Iterable[str]] = None,
    require_formats: Optional[Iterable[str]] = None,
) -> AdapterManifest:
    """Assert adapter manifest capabilities and formats.

    Args:
        adapter (OrchestrationAdapter): Adapter under test.
        require_capabilities (Optional[Iterable[str]]): Capabilities that must be present.
        require_formats (Optional[Iterable[str]]): Export formats that must be present.

    Returns:
        AdapterManifest: Adapter manifest.

    Raises:
        AssertionError: If required capabilities or formats are missing.
        TypeError: If adapter.manifest() does not return AdapterManifest.
    """
    manifest = adapter.manifest()
    if not isinstance(manifest, AdapterManifest):
        raise TypeError('adapter manifest must be AdapterManifest')
    required = tuple(require_capabilities or (CAP_EXPORT, CAP_VALIDATE))
    missing = [cap for cap in required if cap not in manifest.capabilities]
    if missing:
        raise AssertionError(f'missing capabilities: {", ".join(missing)}')
    if require_formats:
        missing_formats = [fmt for fmt in require_formats if fmt not in manifest.export_formats]
        if missing_formats:
            raise AssertionError(f'missing export formats: {", ".join(missing_formats)}')
    return manifest


def assert_export_payload(payload: Mapping[str, object]) -> None:
    """Assert that an export payload has required keys.

    Args:
        payload (Mapping[str, object]): Export payload mapping.

    Raises:
        AssertionError: If required keys are missing.
    """
    missing = [key for key in _EXPORT_KEYS if key not in payload]
    if missing:
        raise AssertionError(f'export payload missing keys: {", ".join(missing)}')


def assert_export_deterministic(
    adapter: OrchestrationAdapter,
    spec: PipelineSpec,
    context: Optional[AdapterContext] = None,
) -> Mapping[str, object]:
    """Assert that adapter export is deterministic.

    Args:
        adapter (OrchestrationAdapter): Adapter under test.
        spec (PipelineSpec): Pipeline specification.
        context (Optional[AdapterContext]): Optional adapter context.

    Returns:
        Mapping[str, object]: Export payload mapping.

    Raises:
        AssertionError: If export payload differs across runs.
    """
    payload = cast(
        Mapping[str, object],
        adapter.export(spec, context, strict=False, export_format='dict'),
    )
    payload_again = cast(
        Mapping[str, object],
        adapter.export(spec, context, strict=False, export_format='dict'),
    )
    if payload != payload_again:
        raise AssertionError('export payload should be deterministic')
    assert_export_payload(payload)
    return payload


def assert_export_format_errors(
    adapter: OrchestrationAdapter,
    spec: PipelineSpec,
    context: Optional[AdapterContext] = None,
) -> None:
    """Assert adapter rejects unknown export formats.

    Args:
        adapter (OrchestrationAdapter): Adapter under test.
        spec (PipelineSpec): Pipeline specification.
        context (Optional[AdapterContext]): Optional adapter context.

    Raises:
        AssertionError: If adapter accepts an unknown export format.
    """
    manifest = adapter.manifest()
    bad_format = 'invalid.format'
    if bad_format in manifest.export_formats:
        bad_format = 'invalid.format.extra'
    try:
        adapter.export(spec, context, strict=False, export_format=bad_format)
    except ValueError:
        return
    raise AssertionError('adapter export must reject unknown export_format')
