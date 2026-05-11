"""Cutover rollout context providers.

Responsibility: expose environment-derived context values for cutover stage assembly.
Usage: monkeypatch or call from cutover projection tests and runtime command assembly.
Boundary: pure context lookup; command-row construction stays in projection modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os

# ============================================================================
# Public API
# ============================================================================


def default_master_provider() -> str:
    """Return the default control-plane master provider."""
    return os.environ.get('DI_EFFECT_MASTER_PROVIDER', 'control_plane')


def default_adapter_provider(provider: str) -> str:
    """Return the adapter provider used for one master provider."""
    _ = provider
    return os.environ.get('DI_EFFECT_ADAPTER_PROVIDER', 'gitlab')


def mcp_profile_for_provider(provider: str) -> str:
    """Return the MCP profile paired with one provider."""
    _ = provider
    return os.environ.get('DI_EFFECT_MCP_PROFILE', 'default')
