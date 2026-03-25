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
    'OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON',
    'OPENSPEC_FULL_CHAIN_DRILL_REPORT_MD',
    'OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX',
    'OPENSPEC_MCP_SMOKE_REPORT_JSON',
    'OPENSPEC_MCP_SMOKE_REPORT_PREFIX',
    'OPENSPEC_ROUTING_SIGNALS_REPORT_JSON',
    'OPENSPEC_ROUTING_SIGNALS_REPORT_MD',
    'OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX',
    'OPENSPEC_RUNTIME_CONTRACT_REPORT_JSON',
    'OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX',
    'OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON',
    'OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON',
    'OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON',
    'OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX',
    'openspec_full_chain_drill_named_report_json',
    'openspec_mcp_smoke_named_report_json',
    'openspec_routing_signals_named_report_json',
    'openspec_runtime_contract_named_report_json',
    'openspec_toolchain_probe_named_report_json',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_ARTIFACTS_ROOT = 'var/artifacts/openspec'
OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX = OPENSPEC_ARTIFACTS_ROOT + '/full_chain_drill'
OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON = OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX + '.json'
OPENSPEC_FULL_CHAIN_DRILL_REPORT_MD = OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX + '.md'
OPENSPEC_MCP_SMOKE_REPORT_PREFIX = OPENSPEC_ARTIFACTS_ROOT + '/mcp_smoke'
OPENSPEC_MCP_SMOKE_REPORT_JSON = OPENSPEC_MCP_SMOKE_REPORT_PREFIX + '.json'
OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX = OPENSPEC_ARTIFACTS_ROOT + '/routing_signals'
OPENSPEC_ROUTING_SIGNALS_REPORT_JSON = OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.json'
OPENSPEC_ROUTING_SIGNALS_REPORT_MD = OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.md'
OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX = OPENSPEC_ARTIFACTS_ROOT + '/runtime_contract'
OPENSPEC_RUNTIME_CONTRACT_REPORT_JSON = OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX + '.json'
OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX = OPENSPEC_ARTIFACTS_ROOT + '/spec_toolchain_probe'
OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON = OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.json'
OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON = OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.live.json'
OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON = OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.mcp.json'

# ============================================================================
# Public API
# ============================================================================


def openspec_full_chain_drill_named_report_json(name: str) -> str:
    """Return a named OpenSpec full-chain drill report under the canonical artifact root.

    Args:
        name (str): Value for `name`.

    Returns:
        str: Computed result.
    """
    token = str(name or '').strip().lstrip('.')
    if not token:
        return OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON
    return OPENSPEC_FULL_CHAIN_DRILL_REPORT_PREFIX + '.{0}.json'.format(token)


def openspec_mcp_smoke_named_report_json(name: str) -> str:
    """Return a named OpenSpec MCP smoke report under the canonical artifact root.

    Args:
        name (str): Value for `name`.

    Returns:
        str: Computed result.
    """
    token = str(name or '').strip().lstrip('.')
    if not token:
        return OPENSPEC_MCP_SMOKE_REPORT_JSON
    return OPENSPEC_MCP_SMOKE_REPORT_PREFIX + '.{0}.json'.format(token)


def openspec_routing_signals_named_report_json(name: str) -> str:
    """Return a named OpenSpec routing-signals report under the canonical artifact root.

    Args:
        name (str): Value for `name`.

    Returns:
        str: Computed result.
    """
    token = str(name or '').strip().lstrip('.')
    if not token:
        return OPENSPEC_ROUTING_SIGNALS_REPORT_JSON
    return OPENSPEC_ROUTING_SIGNALS_REPORT_PREFIX + '.{0}.json'.format(token)


def openspec_runtime_contract_named_report_json(name: str) -> str:
    """Return a named OpenSpec runtime-contract report under the canonical artifact root.

    Args:
        name (str): Value for `name`.

    Returns:
        str: Computed result.
    """
    token = str(name or '').strip().lstrip('.')
    if not token:
        return OPENSPEC_RUNTIME_CONTRACT_REPORT_JSON
    return OPENSPEC_RUNTIME_CONTRACT_REPORT_PREFIX + '.{0}.json'.format(token)


def openspec_toolchain_probe_named_report_json(name: str) -> str:
    """Return a named OpenSpec probe report under the canonical artifact root.

    Args:
        name (str): Value for `name`.

    Returns:
        str: Computed result.
    """
    token = str(name or '').strip().lstrip('.')
    if not token:
        return OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON
    return OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX + '.{0}.json'.format(token)
