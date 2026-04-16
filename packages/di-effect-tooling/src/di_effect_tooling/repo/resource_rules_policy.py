"""Resource rules policy helpers.

Responsibility: Load resource script/URI governance rules from policy TOML.
Usage: Import constants in resource check scripts.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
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

RESOURCE_SCRIPT_SUFFIXES = None  # type: object
RESOURCE_SCRIPT_PACKS_ROOT = None  # type: object
RESOURCE_SCRIPT_REGISTRY_PATH = None  # type: object
RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES = None  # type: object
RESOURCE_SCRIPT_MIN_PACK_PARTS = None  # type: object
RESOURCE_URI_SCAN_SUFFIXES = None  # type: object
RESOURCE_URI_ALLOWED_TEST_ORGS = None  # type: object
RESOURCE_URI_REGISTRY_PATH = None  # type: object


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list value.

    Returns:
        Tuple[str, ...]: Normalized string tuple.

    Raises:
        TypeError: If the payload is not a list of strings.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_positive_int(raw: object) -> int:
    """Convert integer-like value to a positive int.

    Args:
        raw (object): Candidate integer-like value.

    Returns:
        int: Positive integer result.

    Raises:
        TypeError: If the value is not int-like.
        ValueError: If the value cannot be parsed or is less than one.
    """
    if isinstance(raw, int):
        value = raw
    if isinstance(raw, str):
        try:
            value = int(raw.strip())
        except ValueError:
            raise ValueError(f'Expected int-like value, got {raw!r}') from None
    elif not isinstance(raw, int):
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < 1:
        raise ValueError(f'Expected positive int, got {value}')
    return value


def _as_rel_path(raw: object) -> Path:
    """Convert a string path token to normalized relative Path.

    Args:
        raw (object): Candidate relative path token.

    Returns:
        Path: Normalized relative path.

    Raises:
        TypeError: If the path token is not a string.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected str path, got {type(raw).__name__}')
    return Path(normalize_rel_path(raw))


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

    script_locations = payload['script_locations']
    RESOURCE_SCRIPT_SUFFIXES = _as_string_tuple(script_locations['script_suffixes'])
    RESOURCE_SCRIPT_PACKS_ROOT = _as_rel_path(script_locations['packs_root'])
    RESOURCE_SCRIPT_REGISTRY_PATH = _as_rel_path(script_locations['registry_path'])
    RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES = _as_string_tuple(
        script_locations['allowed_non_pack_prefixes']
    )
    RESOURCE_SCRIPT_MIN_PACK_PARTS = _as_positive_int(script_locations['min_pack_parts'])

    uris = payload['uris']
    RESOURCE_URI_SCAN_SUFFIXES = _as_string_tuple(uris['scan_suffixes'])
    RESOURCE_URI_ALLOWED_TEST_ORGS = _as_string_tuple(uris['allowed_test_orgs'])
    RESOURCE_URI_REGISTRY_PATH = _as_rel_path(uris['registry_path'])


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=RESOURCE_RULES_POLICY_ENV,
    default_rel=RESOURCE_RULES_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
