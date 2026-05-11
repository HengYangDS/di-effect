"""Provider manifest assembly.

Responsibility: build adapter manifests from canonical provider descriptors.
Usage: import from platform adapters and registry drift tests.
Boundary: value assembly only; no provider SDK imports, graph compilation, or runtime operations.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_orchestration.contracts.adapters import ADAPTER_KIND_ORCHESTRATION
from di_effect_orchestration.contracts.adapters import AdapterManifest
from di_effect_orchestration.runtime.providers.registry import provider_descriptor

# ============================================================================
# Public API
# ============================================================================


def provider_manifest(provider: str) -> AdapterManifest:
    """Return the adapter manifest for one registry provider."""
    descriptor = provider_descriptor(provider)
    return AdapterManifest(
        name=descriptor.provider_id,
        adapter_type=ADAPTER_KIND_ORCHESTRATION,
        export_formats=descriptor.export_formats,
        capabilities=descriptor.capabilities,
        version=descriptor.package.latest_supported_version,
    )
