"""Module-layout local contract helpers.

Responsibility: resolve the minimal local module contract from module-layout policy state.
Usage: import from module-layout consumers that need kind/reach semantics without context coupling.
Boundary: pure policy helpers only; no filesystem access, AST analysis, or policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_compat.runtime.attrs as attrs
from di_effect_tooling.repo.module_layout.policy_parsing import context_spec

# ============================================================================
# Types and Constants
# ============================================================================

_VALID_CONTRACT_KINDS = {'logic', 'entry', 'proof'}
_VALID_CONTRACT_REACH = {'private', 'shared', 'public'}

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ModuleLayoutContract:
    """Minimal local module contract for layout projection."""

    kind: str
    reach: str


def context_contract(policy: dict, context: str) -> Optional[ModuleLayoutContract]:
    """Return the resolved local contract for one module-layout context."""
    spec = context_spec(policy, context)
    contract = spec.get('contract') if isinstance(spec, dict) else None
    if not isinstance(contract, dict):
        return None
    kind = _contract_kind(contract.get('kind'))
    reach = _contract_reach(contract.get('reach'))
    if kind is None or reach is None:
        return None
    return ModuleLayoutContract(kind=kind, reach=reach)


def context_contract_kind(policy: dict, context: str) -> Optional[str]:
    """Return the resolved contract kind for one context."""
    contract = context_contract(policy, context)
    return contract.kind if contract is not None else None


def context_contract_reach(policy: dict, context: str) -> Optional[str]:
    """Return the resolved contract reach for one context."""
    contract = context_contract(policy, context)
    return contract.reach if contract is not None else None


# ============================================================================
# Private Helpers
# ============================================================================


def _contract_kind(raw: object) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    return token if token in _VALID_CONTRACT_KINDS else None


def _contract_reach(raw: object) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    return token if token in _VALID_CONTRACT_REACH else None
