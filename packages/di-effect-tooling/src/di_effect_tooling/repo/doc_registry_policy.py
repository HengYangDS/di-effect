"""Doc registry policy helpers.

Responsibility: Load doc registry governance rules from policy TOML.
Usage: Import constants in doc registry checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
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

_DEFAULT_ROOT = ''
_DEFAULT_REGISTRY = ''
_DEFAULT_DOC_ID_PATTERN = ''
_DEFAULT_ALLOWED_STATUS = ()
_DEFAULT_DOMAIN_MAP_COLS = 1
_DEFAULT_REGISTRY_COLS = 1
_DEFAULT_COVERAGE_EXCLUDE_DIRS = ()
_DEFAULT_DOMAIN_MAP = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.
        normalize_paths (bool): Normalize values as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_positive_int(raw: object, *, fallback: int) -> int:
    """Convert an int-like value to positive integer.

    Args:
        raw (object): Candidate value.
        fallback (int): Fallback integer.

    Returns:
        int: Parsed integer, or fallback.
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


def _as_rel_path(raw: object, *, fallback: str) -> str:
    """Convert raw path token to normalized relative path string.

    Args:
        raw (object): Candidate path token.
        fallback (str): Fallback path token.

    Returns:
        str: Normalized path token.
    """
    if not isinstance(raw, str):
        return fallback
    token = normalize_rel_path(raw)
    return token if token else fallback


def _parse_domain_map(raw: object) -> Tuple[Tuple[str, str], ...]:
    """Parse fallback domain map rows.

    Args:
        raw (object): Raw list payload.

    Returns:
        Tuple[Tuple[str, str], ...]: Parsed (prefix, code) rows.
    """
    if not isinstance(raw, list):
        return tuple(_DEFAULT_DOMAIN_MAP)
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        prefix = item.get('prefix')
        code = item.get('code')
        if not isinstance(prefix, str) or not isinstance(code, str):
            continue
        rows.append((normalize_rel_path(prefix), code.strip()))
    return tuple(rows) if rows else tuple(_DEFAULT_DOMAIN_MAP)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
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

    defaults = payload.get('defaults')
    if isinstance(defaults, dict):
        DOC_REGISTRY_DEFAULT_ROOT = _as_rel_path(defaults.get('root'), fallback=_DEFAULT_ROOT)
        DOC_REGISTRY_DEFAULT_REGISTRY = _as_rel_path(
            defaults.get('registry'),
            fallback=_DEFAULT_REGISTRY,
        )

    validation = payload.get('validation')
    if isinstance(validation, dict):
        raw_pattern = validation.get('doc_id_pattern')
        if isinstance(raw_pattern, str) and raw_pattern.strip():
            DOC_REGISTRY_DOC_ID_PATTERN = raw_pattern.strip()
        DOC_REGISTRY_ALLOWED_STATUS = _as_string_tuple(
            validation.get('allowed_statuses'),
            fallback=_DEFAULT_ALLOWED_STATUS,
        )
        DOC_REGISTRY_DOMAIN_MAP_COLS = _as_positive_int(
            validation.get('domain_map_cols'),
            fallback=_DEFAULT_DOMAIN_MAP_COLS,
        )
        DOC_REGISTRY_REGISTRY_COLS = _as_positive_int(
            validation.get('registry_cols'),
            fallback=_DEFAULT_REGISTRY_COLS,
        )
        DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS = _as_string_tuple(
            validation.get('coverage_exclude_dirs'),
            fallback=_DEFAULT_COVERAGE_EXCLUDE_DIRS,
            normalize_paths=True,
        )

    domain_map = payload.get('domain_map')
    if isinstance(domain_map, dict):
        DOC_REGISTRY_DEFAULT_DOMAIN_MAP = _parse_domain_map(domain_map.get('fallback'))

    DOC_REGISTRY_DOC_ID_RE = re.compile(DOC_REGISTRY_DOC_ID_PATTERN)


# ============================================================================
# Module State
# ============================================================================

DOC_REGISTRY_DEFAULT_ROOT = _DEFAULT_ROOT
DOC_REGISTRY_DEFAULT_REGISTRY = _DEFAULT_REGISTRY
DOC_REGISTRY_DOC_ID_PATTERN = _DEFAULT_DOC_ID_PATTERN
DOC_REGISTRY_DOC_ID_RE = re.compile(DOC_REGISTRY_DOC_ID_PATTERN)
DOC_REGISTRY_ALLOWED_STATUS = tuple(_DEFAULT_ALLOWED_STATUS)
DOC_REGISTRY_DOMAIN_MAP_COLS = _DEFAULT_DOMAIN_MAP_COLS
DOC_REGISTRY_REGISTRY_COLS = _DEFAULT_REGISTRY_COLS
DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS = tuple(_DEFAULT_COVERAGE_EXCLUDE_DIRS)
DOC_REGISTRY_DEFAULT_DOMAIN_MAP = tuple(_DEFAULT_DOMAIN_MAP)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_REGISTRY_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_ROOT = DOC_REGISTRY_DEFAULT_ROOT
_DEFAULT_REGISTRY = DOC_REGISTRY_DEFAULT_REGISTRY
_DEFAULT_DOC_ID_PATTERN = DOC_REGISTRY_DOC_ID_PATTERN
_DEFAULT_ALLOWED_STATUS = DOC_REGISTRY_ALLOWED_STATUS
_DEFAULT_DOMAIN_MAP_COLS = DOC_REGISTRY_DOMAIN_MAP_COLS
_DEFAULT_REGISTRY_COLS = DOC_REGISTRY_REGISTRY_COLS
_DEFAULT_COVERAGE_EXCLUDE_DIRS = DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS
_DEFAULT_DOMAIN_MAP = DOC_REGISTRY_DEFAULT_DOMAIN_MAP

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_REGISTRY_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
