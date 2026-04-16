"""Doc registry policy helpers.

Responsibility: Load doc registry governance rules from policy TOML.
Usage: Import constants in doc registry checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_REGISTRY_ALLOWED_STATUS',
    'DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS',
    'DOC_REGISTRY_DEFAULT_DOMAIN_MAP',
    'DOC_REGISTRY_DEFAULT_REGISTRY',
    'DOC_REGISTRY_DEFAULT_ROOT',
    'DOC_REGISTRY_DOC_ID_PATTERN',
    'DOC_REGISTRY_DOC_ID_RE',
    'DOC_REGISTRY_DOMAIN_MAP_COLS',
    'DOC_REGISTRY_POLICY_DEFAULT_PATH',
    'DOC_REGISTRY_POLICY_ENV',
    'DOC_REGISTRY_POLICY_PATH',
    'DOC_REGISTRY_REGISTRY_COLS',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_REGISTRY_POLICY_ENV = 'DI_EFFECT_DOC_REGISTRY_POLICY_PATH'
DOC_REGISTRY_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_registry.toml')
DOC_REGISTRY_POLICY_PATH = DOC_REGISTRY_POLICY_DEFAULT_PATH.as_posix()

DOC_REGISTRY_DEFAULT_ROOT = None  # type: object
DOC_REGISTRY_DEFAULT_REGISTRY = None  # type: object
DOC_REGISTRY_DOC_ID_PATTERN = None  # type: object
DOC_REGISTRY_DOC_ID_RE = None  # type: object
DOC_REGISTRY_ALLOWED_STATUS = None  # type: object
DOC_REGISTRY_DOMAIN_MAP_COLS = None  # type: object
DOC_REGISTRY_REGISTRY_COLS = None  # type: object
DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS = None  # type: object
DOC_REGISTRY_DEFAULT_DOMAIN_MAP = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): Normalize values as relative paths when True.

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
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_positive_int(raw: object) -> int:
    """Convert an int-like value to positive integer.

    Args:
        raw (object): Candidate value.

    Returns:
        int: Parsed integer.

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


def _as_rel_path(raw: object) -> str:
    """Convert raw path token to normalized relative path string.

    Args:
        raw (object): Candidate path token.

    Returns:
        str: Normalized path token.

    Raises:
        TypeError: If the payload is not a string path token.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected str path, got {type(raw).__name__}')
    return normalize_rel_path(raw)


def _parse_domain_map(raw: object) -> Tuple[Tuple[str, str], ...]:
    """Parse fallback domain map rows.

    Args:
        raw (object): Raw list payload.

    Returns:
        Tuple[Tuple[str, str], ...]: Parsed (prefix, code) rows.

    Raises:
        TypeError: If the payload is not a list of dictionaries with string prefix/code values.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_mapping = cast(Dict[str, object], item)
        prefix = item_mapping['prefix']
        code = item_mapping['code']
        if not isinstance(prefix, str) or not isinstance(code, str):
            raise TypeError('domain_map rows require prefix:str and code:str')
        rows.append((normalize_rel_path(prefix), code.strip()))
    return tuple(rows)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: If the payload contains invalid field types.
    """
    global DOC_REGISTRY_DEFAULT_ROOT  # noqa: PLW0603
    global DOC_REGISTRY_DEFAULT_REGISTRY  # noqa: PLW0603
    global DOC_REGISTRY_DOC_ID_PATTERN  # noqa: PLW0603
    global DOC_REGISTRY_DOC_ID_RE  # noqa: PLW0603
    global DOC_REGISTRY_ALLOWED_STATUS  # noqa: PLW0603
    global DOC_REGISTRY_DOMAIN_MAP_COLS  # noqa: PLW0603
    global DOC_REGISTRY_REGISTRY_COLS  # noqa: PLW0603
    global DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS  # noqa: PLW0603
    global DOC_REGISTRY_DEFAULT_DOMAIN_MAP  # noqa: PLW0603

    defaults = payload['defaults']
    DOC_REGISTRY_DEFAULT_ROOT = _as_rel_path(defaults['root'])
    DOC_REGISTRY_DEFAULT_REGISTRY = _as_rel_path(
        defaults['registry'],
    )

    validation = payload['validation']
    raw_pattern = validation['doc_id_pattern']
    if not isinstance(raw_pattern, str):
        raise TypeError(f'Expected validation.doc_id_pattern str, got {type(raw_pattern).__name__}')
    DOC_REGISTRY_DOC_ID_PATTERN = raw_pattern.strip()
    DOC_REGISTRY_ALLOWED_STATUS = _as_string_tuple(
        validation['allowed_statuses'],
    )
    DOC_REGISTRY_DOMAIN_MAP_COLS = _as_positive_int(
        validation['domain_map_cols'],
    )
    DOC_REGISTRY_REGISTRY_COLS = _as_positive_int(
        validation['registry_cols'],
    )
    DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS = _as_string_tuple(
        validation['coverage_exclude_dirs'],
        normalize_paths=True,
    )

    domain_map = payload['domain_map']
    DOC_REGISTRY_DEFAULT_DOMAIN_MAP = _parse_domain_map(domain_map['fallback'])

    DOC_REGISTRY_DOC_ID_RE = re.compile(DOC_REGISTRY_DOC_ID_PATTERN)


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_REGISTRY_POLICY_ENV,
    default_rel=DOC_REGISTRY_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
