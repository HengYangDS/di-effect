"""Shared defaults for OpenSpec artifact paths.

Responsibility: Provide canonical OpenSpec evidence artifact path constants.
Usage: Import constants/helpers instead of hard-coded openspec artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OPENSPEC_ARTIFACTS_ROOT',
    'OPENSPEC_ROUTING_SIGNALS_REPORT_JSON',
    'OPENSPEC_ROUTING_SIGNALS_REPORT_MD',
    'OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX',
    'OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON',
    'OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON',
    'OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON',
    'OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX',
    'openspec_routing_signals_named_report_json',
    'openspec_toolchain_probe_named_report_json',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_ARTIFACTS_ROOT = 'var/artifacts/openspec'
OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX = OPENSPEC_ARTIFACTS_ROOT + '/routing_signals'
OPENSPEC_ROUTING_SIGNALS_REPORT_JSON = OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.json'
OPENSPEC_ROUTING_SIGNALS_REPORT_MD = OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.md'
OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX = OPENSPEC_ARTIFACTS_ROOT + '/spec_toolchain_probe'
OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON = OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.json'
OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON = OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.live.json'
OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON = OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.mcp.json'

# ============================================================================
# Public API
# ============================================================================


def openspec_routing_signals_named_report_json(name: str) -> str:
    """Return a named OpenSpec routing-signals report under the canonical artifact root."""
    token = str(name or '').strip().lstrip('.')
    if not token:
        return OPENSPEC_ROUTING_SIGNALS_REPORT_JSON
    return OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.{0}.json'.format(token)


def openspec_toolchain_probe_named_report_json(name: str) -> str:
    """Return a named OpenSpec probe report under the canonical artifact root.

    Args:
        name (str): Variant suffix inserted between the prefix and ``.json``.

    Returns:
        str: Canonical OpenSpec probe report path.
    """
    token = str(name or '').strip().lstrip('.')
    if not token:
        return OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON
    return OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.{0}.json'.format(token)
