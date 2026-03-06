"""Resource rules policy helpers.

Responsibility: Load resource script/URI governance rules from policy TOML.
Usage: Import constants in resource check scripts.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RESOURCE_RULES_POLICY_DEFAULT_PATH',
    'RESOURCE_RULES_POLICY_ENV',
    'RESOURCE_RULES_POLICY_PATH',
    'RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES',
    'RESOURCE_SCRIPT_MIN_PACK_PARTS',
    'RESOURCE_SCRIPT_PACKS_ROOT',
    'RESOURCE_SCRIPT_REGISTRY_PATH',
    'RESOURCE_SCRIPT_SUFFIXES',
    'RESOURCE_URI_ALLOWED_TEST_ORGS',
    'RESOURCE_URI_REGISTRY_PATH',
    'RESOURCE_URI_SCAN_SUFFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

RESOURCE_RULES_POLICY_ENV = 'DI_EFFECT_RESOURCE_RULES_POLICY_PATH'
RESOURCE_RULES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/resource_rules.toml')
RESOURCE_RULES_POLICY_PATH = RESOURCE_RULES_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_RESOURCE_SCRIPT_SUFFIXES = ()
_DEFAULT_RESOURCE_SCRIPT_PACKS_ROOT = Path('.')
_DEFAULT_RESOURCE_SCRIPT_REGISTRY_PATH = Path('.')
_DEFAULT_RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES = ()
_DEFAULT_RESOURCE_SCRIPT_MIN_PACK_PARTS = 1

_DEFAULT_RESOURCE_URI_SCAN_SUFFIXES = ()
_DEFAULT_RESOURCE_URI_ALLOWED_TEST_ORGS = ()
_DEFAULT_RESOURCE_URI_REGISTRY_PATH = Path('.')

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list value.
        fallback (Sequence[str]): Fallback tuple source.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_positive_int(raw: object, *, fallback: int) -> int:
    """Convert integer-like value to a positive int.

    Args:
        raw (object): Candidate integer-like value.
        fallback (int): Fallback integer value.

    Returns:
        int: Positive integer result.
    """
    if isinstance(raw, int):
        return raw if raw >= 1 else fallback
    if isinstance(raw, str):
        try:
            parsed = int(raw.strip())
        except ValueError:
            return fallback
        return parsed if parsed >= 1 else fallback
    return fallback


def _as_rel_path(raw: object, *, fallback: Path) -> Path:
    """Convert a string path token to normalized relative Path.

    Args:
        raw (object): Candidate relative path token.
        fallback (Path): Fallback relative path.

    Returns:
        Path: Normalized relative path.
    """
    if not isinstance(raw, str):
        return Path(fallback)
    token = normalize_rel_path(raw)
    if not token:
        return Path(fallback)
    return Path(token)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global RESOURCE_SCRIPT_SUFFIXES  # noqa: PLW0603
    global RESOURCE_SCRIPT_PACKS_ROOT  # noqa: PLW0603
    global RESOURCE_SCRIPT_REGISTRY_PATH  # noqa: PLW0603
    global RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES  # noqa: PLW0603
    global RESOURCE_SCRIPT_MIN_PACK_PARTS  # noqa: PLW0603
    global RESOURCE_URI_SCAN_SUFFIXES  # noqa: PLW0603
    global RESOURCE_URI_ALLOWED_TEST_ORGS  # noqa: PLW0603
    global RESOURCE_URI_REGISTRY_PATH  # noqa: PLW0603

    script_locations = payload.get('script_locations')
    if isinstance(script_locations, dict):
        RESOURCE_SCRIPT_SUFFIXES = _as_string_tuple(
            script_locations.get('script_suffixes'),
            fallback=_DEFAULT_RESOURCE_SCRIPT_SUFFIXES,
        )
        RESOURCE_SCRIPT_PACKS_ROOT = _as_rel_path(
            script_locations.get('packs_root'),
            fallback=_DEFAULT_RESOURCE_SCRIPT_PACKS_ROOT,
        )
        RESOURCE_SCRIPT_REGISTRY_PATH = _as_rel_path(
            script_locations.get('registry_path'),
            fallback=_DEFAULT_RESOURCE_SCRIPT_REGISTRY_PATH,
        )
        RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES = _as_string_tuple(
            script_locations.get('allowed_non_pack_prefixes'),
            fallback=_DEFAULT_RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES,
        )
        RESOURCE_SCRIPT_MIN_PACK_PARTS = _as_positive_int(
            script_locations.get('min_pack_parts'),
            fallback=_DEFAULT_RESOURCE_SCRIPT_MIN_PACK_PARTS,
        )

    uris = payload.get('uris')
    if isinstance(uris, dict):
        RESOURCE_URI_SCAN_SUFFIXES = _as_string_tuple(
            uris.get('scan_suffixes'),
            fallback=_DEFAULT_RESOURCE_URI_SCAN_SUFFIXES,
        )
        RESOURCE_URI_ALLOWED_TEST_ORGS = _as_string_tuple(
            uris.get('allowed_test_orgs'),
            fallback=_DEFAULT_RESOURCE_URI_ALLOWED_TEST_ORGS,
        )
        RESOURCE_URI_REGISTRY_PATH = _as_rel_path(
            uris.get('registry_path'),
            fallback=_DEFAULT_RESOURCE_URI_REGISTRY_PATH,
        )


# ============================================================================
# Module State
# ============================================================================

RESOURCE_SCRIPT_SUFFIXES = tuple(_DEFAULT_RESOURCE_SCRIPT_SUFFIXES)
RESOURCE_SCRIPT_PACKS_ROOT = Path(_DEFAULT_RESOURCE_SCRIPT_PACKS_ROOT)
RESOURCE_SCRIPT_REGISTRY_PATH = Path(_DEFAULT_RESOURCE_SCRIPT_REGISTRY_PATH)
RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES = tuple(
    _DEFAULT_RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES
)
RESOURCE_SCRIPT_MIN_PACK_PARTS = _DEFAULT_RESOURCE_SCRIPT_MIN_PACK_PARTS

RESOURCE_URI_SCAN_SUFFIXES = tuple(_DEFAULT_RESOURCE_URI_SCAN_SUFFIXES)
RESOURCE_URI_ALLOWED_TEST_ORGS = tuple(_DEFAULT_RESOURCE_URI_ALLOWED_TEST_ORGS)
RESOURCE_URI_REGISTRY_PATH = Path(_DEFAULT_RESOURCE_URI_REGISTRY_PATH)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=RESOURCE_RULES_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_RESOURCE_SCRIPT_SUFFIXES = RESOURCE_SCRIPT_SUFFIXES
_DEFAULT_RESOURCE_SCRIPT_PACKS_ROOT = RESOURCE_SCRIPT_PACKS_ROOT
_DEFAULT_RESOURCE_SCRIPT_REGISTRY_PATH = RESOURCE_SCRIPT_REGISTRY_PATH
_DEFAULT_RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES = RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES
_DEFAULT_RESOURCE_SCRIPT_MIN_PACK_PARTS = RESOURCE_SCRIPT_MIN_PACK_PARTS
_DEFAULT_RESOURCE_URI_SCAN_SUFFIXES = RESOURCE_URI_SCAN_SUFFIXES
_DEFAULT_RESOURCE_URI_ALLOWED_TEST_ORGS = RESOURCE_URI_ALLOWED_TEST_ORGS
_DEFAULT_RESOURCE_URI_REGISTRY_PATH = RESOURCE_URI_REGISTRY_PATH

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=RESOURCE_RULES_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
