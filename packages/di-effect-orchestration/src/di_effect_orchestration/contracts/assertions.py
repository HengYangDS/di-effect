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

from di_effect_orchestration.contracts.adapters import CAP_EXPORT
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.contracts.adapters import OrchestrationAdapter
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource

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
    """Assert adapter manifest capabilities and formats."""
    manifest = adapter.manifest()
    if not isinstance(manifest, AdapterManifest):
        raise TypeError('adapter manifest must be AdapterManifest')
    required = tuple(require_capabilities or (CAP_EXPORT,))
    missing = [cap for cap in required if cap not in manifest.capabilities]
    if missing:
        raise AssertionError(f'missing capabilities: {", ".join(missing)}')
    if require_formats:
        missing_formats = [fmt for fmt in require_formats if fmt not in manifest.export_formats]
        if missing_formats:
            raise AssertionError(f'missing export formats: {", ".join(missing_formats)}')
    return manifest


def assert_export_payload(payload: Mapping[str, object]) -> None:
    """Assert that an export payload has required keys."""
    missing = [key for key in _EXPORT_KEYS if key not in payload]
    if missing:
        raise AssertionError(f'export payload missing keys: {", ".join(missing)}')


def assert_export_deterministic(
    adapter: OrchestrationAdapter,
    source: CompiledOrchestrationSource,
) -> Mapping[str, object]:
    """Assert that adapter export is deterministic."""
    payload = cast(
        Mapping[str, object],
        adapter.export(source, export_format='dict'),
    )
    payload_again = cast(
        Mapping[str, object],
        adapter.export(source, export_format='dict'),
    )
    if payload != payload_again:
        raise AssertionError('export payload should be deterministic')
    assert_export_payload(payload)
    return payload


def assert_export_format_errors(
    adapter: OrchestrationAdapter,
    source: CompiledOrchestrationSource,
) -> None:
    """Assert adapter rejects unknown export formats."""
    manifest = adapter.manifest()
    bad_format = 'invalid.format'
    if bad_format in manifest.export_formats:
        bad_format = 'invalid.format.extra'
    try:
        adapter.export(source, export_format=bad_format)
    except ValueError:
        return
    raise AssertionError('adapter export must reject unknown export_format')
