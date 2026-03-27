"""Explicit domain boundaries for di-effect-tooling decomposition planning.

Responsibility: Define tracked tooling-domain ownership and migration rules.
Usage: Import in governance checks or planning helpers that classify import ownership.
Boundary: Constants and pure lookup helpers only; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOMAIN_BOUNDARY_VERSION',
    'MIGRATION_RULES',
    'TOOLING_DOMAIN_BOUNDARIES',
    'domain_owner_for_import',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOMAIN_BOUNDARY_VERSION = '2026-03-22.v1'

TOOLING_DOMAIN_BOUNDARIES = {
    'cli-runtime': {
        'owner_package': 'di-effect-tooling',
        'scope': (
            'CLI glue, config hydration, process wrappers, repo path resolution, '
            'small adapters around domain packages.'
        ),
    },
    'mcp-runtime': {
        'owner_package': 'di-effect-tooling',
        'scope': 'MCP assembly/render/bootstrap/inspect and server launching runtime.',
    },
    'repo-governance': {
        'owner_package': 'di-effect-tooling',
        'scope': 'Repo policy checks and governance enforcement for monorepo hygiene.',
    },
    'autonomy-orchestration': {
        'owner_package': 'di-effect-orchestration',
        'scope': (
            'Temporal workflow contracts, schedule payload builders, '
            'worker retry semantics, orchestration interoperability.'
        ),
    },
    'temporal-namespace-governance': {
        'owner_package': 'di-effect-governance',
        'scope': 'Canonical namespace policy and isolation checks for Temporal runtime.',
    },
}

MIGRATION_RULES = (
    {
        'rule': 'domain-purity',
        'description': (
            'When business semantics are orchestration/governance-specific, '
            'implement in domain package and keep tooling as adapter.'
        ),
    },
    {
        'rule': 'thin-script-shell',
        'description': (
            'Scripts should parse CLI and delegate to package APIs; '
            'scripts must not be semantic SSOT.'
        ),
    },
    {
        'rule': 'compatibility-window',
        'description': (
            'Tooling wrappers may forward to new package paths during migration, '
            'then removed after two release waves.'
        ),
    },
)


def domain_owner_for_import(import_path: str) -> str:
    """Resolve owner package by import path prefix.

    Args:
        import_path (str): Import path to classify by owning package.

    Returns:
        str: Package name that owns the import path.
    """
    path = str(import_path or '').strip()
    if path.startswith('di_effect_orchestration.'):
        return 'di-effect-orchestration'
    if path.startswith('di_effect_governance.'):
        return 'di-effect-governance'
    return 'di-effect-tooling'
