"""Public import contract policy helpers.

Responsibility: Load public documentation import contracts from policy TOML.
Usage: Import constants in doc/example import contract checks.
Boundary: Parse tracked policy only; no repository scanning here.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS',
    'PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES',
    'PUBLIC_IMPORT_CONTRACTS_CONTRACTS',
    'PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH',
    'PUBLIC_IMPORT_CONTRACTS_POLICY_ENV',
    'PUBLIC_IMPORT_CONTRACTS_POLICY_PATH',
    'PUBLIC_IMPORT_CONTRACTS_TARGETS',
    'PublicImportContract',
]

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_IMPORT_CONTRACTS_POLICY_ENV = 'DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_POLICY_PATH'
PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/public_import_contracts.toml'
)
PUBLIC_IMPORT_CONTRACTS_POLICY_PATH = PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()

PUBLIC_IMPORT_CONTRACTS_TARGETS = None  # type: object
PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES = None  # type: object
PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS = None  # type: object
PUBLIC_IMPORT_CONTRACTS_CONTRACTS = None  # type: object


@frozen
class PublicImportContract:
    """Tracked canonical import path for one public symbol.

    Attributes:
        symbol (str): Public symbol name referenced by docs or examples.
        canonical_import (str): Canonical import path that must be used for the symbol.
        forbidden_from (Tuple[str, ...]): Import path prefixes that must not expose the symbol.
    """

    symbol: str
    canonical_import: str
    forbidden_from: Tuple[str, ...]


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_contracts(raw: object) -> Tuple[PublicImportContract, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    contracts = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_mapping = cast(Dict[str, object], item)
        symbol = str(item_mapping.get('symbol', '')).strip()
        canonical_import = str(item_mapping.get('canonical_import', '')).strip()
        forbidden_from = _as_string_tuple(item_mapping.get('forbidden_from', []))
        if not symbol:
            raise ValueError('Each contract requires a non-empty symbol')
        if not canonical_import:
            raise ValueError(f'Contract `{symbol}` requires canonical_import')
        if not forbidden_from:
            raise ValueError(f'Contract `{symbol}` requires forbidden_from entries')
        contracts.append(
            PublicImportContract(
                symbol=symbol,
                canonical_import=canonical_import,
                forbidden_from=forbidden_from,
            )
        )
    return tuple(contracts)


def _apply_payload(payload: dict) -> None:
    global PUBLIC_IMPORT_CONTRACTS_TARGETS  # noqa: PLW0603
    global PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES  # noqa: PLW0603
    global PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS  # noqa: PLW0603
    global PUBLIC_IMPORT_CONTRACTS_CONTRACTS  # noqa: PLW0603

    scan = payload['scan']
    PUBLIC_IMPORT_CONTRACTS_TARGETS = _as_string_tuple(scan['targets'], normalize_paths=True)
    PUBLIC_IMPORT_CONTRACTS_CODE_FENCE_LANGUAGES = _as_string_tuple(scan['code_fence_languages'])
    PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS = _as_string_tuple(scan['allow_context_tokens'])
    PUBLIC_IMPORT_CONTRACTS_CONTRACTS = _as_contracts(payload['contract'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PUBLIC_IMPORT_CONTRACTS_POLICY_ENV,
    default_rel=PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
