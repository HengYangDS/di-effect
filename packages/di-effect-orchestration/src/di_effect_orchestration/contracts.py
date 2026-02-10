"""Contract test helpers for orchestration adapters."""

from typing import Iterable
from typing import Mapping
from typing import Optional

from di_effect_data.pipeline import PipelineSpec
from di_effect_data.runtime import AdapterContext
from di_effect_orchestration.adapters import AdapterManifest
from di_effect_orchestration.adapters import CAP_EXPORT
from di_effect_orchestration.adapters import CAP_VALIDATE
from di_effect_orchestration.adapters import OrchestrationAdapter

_EXPORT_KEYS = (
    'name',
    'order',
    'edges',
    'pipeline_metadata',
    'tasks',
    'context',
    'issues',
)


def assert_manifest(
    adapter: OrchestrationAdapter,
    *,
    require_capabilities: Optional[Iterable[str]] = None,
    require_formats: Optional[Iterable[str]] = None,
) -> AdapterManifest:
    manifest = adapter.manifest()
    if not isinstance(manifest, AdapterManifest):
        raise AssertionError('adapter manifest must be AdapterManifest')
    required = tuple(require_capabilities or (CAP_EXPORT, CAP_VALIDATE))
    missing = [cap for cap in required if cap not in manifest.capabilities]
    if missing:
        raise AssertionError('missing capabilities: {}'.format(', '.join(missing)))
    if require_formats:
        missing_formats = [fmt for fmt in require_formats if fmt not in manifest.export_formats]
        if missing_formats:
            raise AssertionError('missing export formats: {}'.format(', '.join(missing_formats)))
    return manifest


def assert_export_payload(payload: Mapping[str, object]) -> None:
    missing = [key for key in _EXPORT_KEYS if key not in payload]
    if missing:
        raise AssertionError('export payload missing keys: {}'.format(', '.join(missing)))


def assert_export_deterministic(
    adapter: OrchestrationAdapter,
    spec: PipelineSpec,
    context: Optional[AdapterContext] = None,
) -> Mapping[str, object]:
    payload = adapter.export(spec, context, strict=False, export_format='dict')
    payload_again = adapter.export(spec, context, strict=False, export_format='dict')
    if payload != payload_again:
        raise AssertionError('export payload should be deterministic')
    assert_export_payload(payload)
    return payload


def assert_export_format_errors(
    adapter: OrchestrationAdapter,
    spec: PipelineSpec,
    context: Optional[AdapterContext] = None,
) -> None:
    manifest = adapter.manifest()
    bad_format = 'invalid.format'
    if bad_format in manifest.export_formats:
        bad_format = 'invalid.format.extra'
    try:
        adapter.export(spec, context, strict=False, export_format=bad_format)
    except ValueError:
        return
    raise AssertionError('adapter export must reject unknown export_format')


__all__ = [
    'assert_manifest',
    'assert_export_payload',
    'assert_export_deterministic',
    'assert_export_format_errors',
]
