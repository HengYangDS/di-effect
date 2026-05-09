"""Provider export-format resolution.

Responsibility: Resolve and validate provider export formats from canonical descriptors.
Usage: Import from platform adapters before dispatching provider-native projection handlers.
Boundary: Format normalization only; no adapter manifests, provider SDK imports, or graph assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_orchestration.runtime.providers.registry import provider_descriptor

# ============================================================================
# Public API
# ============================================================================


def provider_default_export_format(provider: str) -> str:
    """Return one provider's canonical default export format."""
    return provider_descriptor(provider).default_export_format


def resolve_provider_export_format(
    provider: str,
    requested: Optional[str] = None,
    *,
    configured: Optional[str] = None,
) -> str:
    """Return a validated provider export format.

    ``requested`` is the per-call override. ``configured`` is the adapter instance default.
    When both are absent, the provider descriptor default is used.
    """
    descriptor = provider_descriptor(provider)
    candidate = requested if requested is not None else configured
    if candidate is None:
        candidate = descriptor.default_export_format
    format_name = normalize_non_empty_str(candidate, field='export_format')
    if format_name not in descriptor.export_formats:
        allowed = ', '.join(descriptor.export_formats)
        msg = f'{descriptor.provider_id} export_format must be one of {allowed} (got {format_name})'
        raise ValueError(msg)
    return format_name
