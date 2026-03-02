"""Environment override helpers for tooling config workflows.

Responsibility: Normalize env-derived config overrides for tooling and CLI flows.
Usage: Call env_prefix_from_path/collect_env_keys/env_overrides/parse_env_value.
Boundary: No file IO or CLI wiring.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional

import di_effect_core.config.env as env_module
from di_effect_stdlib.constants.bools import STR_TO_BOOL

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_env_keys',
    'DEFAULT_ENV_FALLBACK',
    'DEFAULT_ENV_PREFIX',
    'default_env_prefix',
    'env_overrides',
    'env_prefix_from_path',
    'parse_env_value',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ENV_PREFIX = 'DI_EFFECT_'
DEFAULT_ENV_FALLBACK = 'SCRIPT'
_SLUG_PATTERN = re.compile(r'[^A-Za-z0-9]+')

# ============================================================================
# Public API
# ============================================================================


def env_prefix_from_path(
    path: Optional[Path],
    *,
    prefix: str = DEFAULT_ENV_PREFIX,
    fallback: str = DEFAULT_ENV_FALLBACK,
) -> Optional[str]:
    """Derive the config env prefix from a path.

    Args:
        path (Optional[Path]): Path used to infer the prefix.
        prefix (str): Prefix to prepend to the derived slug.
        fallback (str): Fallback slug when the path stem is empty.

    Returns:
        Optional[str]: Derived env prefix or None.
    """
    if path is None:
        return None
    stem = path.stem
    slug = _SLUG_PATTERN.sub('_', stem).strip('_').upper()
    return prefix + (slug or fallback) + '_'


def default_env_prefix(
    *,
    prefix: str = DEFAULT_ENV_PREFIX,
    fallback: str = DEFAULT_ENV_FALLBACK,
) -> str:
    """Return the default environment prefix when no path is available.

    Args:
        prefix (str): Prefix to prepend to the fallback slug.
        fallback (str): Fallback slug when no path is available.

    Returns:
        str: Default environment prefix string.
    """
    return prefix + fallback + '_'


def parse_env_value(raw: Optional[str]) -> Any:
    """Parse an environment value into a native type.

    Args:
        raw (Optional[str]): Raw environment value.

    Returns:
        Any: Parsed value (bool, JSON, or string).
    """
    if raw is None:
        return None
    stripped = raw.strip()
    if not stripped:
        return ''
    normalized = stripped.lower()
    if normalized in STR_TO_BOOL:
        return STR_TO_BOOL[normalized]
    try:
        return json.loads(stripped)
    except (TypeError, ValueError):
        return stripped


def collect_env_keys(
    prefix: str,
    *,
    environ: Optional[Mapping[str, str]] = None,
    case_insensitive: bool = False,
) -> List[str]:
    """Collect config keys from the environment.

    Args:
        prefix (str): Environment variable prefix to scan.
        environ (Optional[Mapping[str, str]]): Environment mapping override.
        case_insensitive (bool): Whether to match keys case-insensitively.

    Returns:
        List[str]: Discovered config keys (lowercased).
    """
    env = environ or os.environ
    keys: List[str] = []
    if case_insensitive:
        prefix_cmp = prefix.lower()
        for env_key in env:
            if env_key.lower().startswith(prefix_cmp):
                suffix = env_key[len(prefix) :]
                if suffix:
                    keys.append(suffix.lower())
        return keys

    for env_key in env:
        if env_key.startswith(prefix):
            suffix = env_key[len(prefix) :]
            if suffix:
                keys.append(suffix.lower())
    return keys


def env_overrides(
    prefix: str,
    keys: Iterable[str],
    *,
    environ: Optional[Mapping[str, str]] = None,
    case_insensitive: bool = False,
) -> Dict[str, Any]:
    """Resolve environment overrides for config keys.

    Args:
        prefix (str): Environment variable prefix.
        keys (Iterable[str]): Keys to resolve from the environment.
        environ (Optional[Mapping[str, str]]): Environment mapping override.
        case_insensitive (bool): Whether to match keys case-insensitively.

    Returns:
        Dict[str, Any]: Parsed override mapping.
    """
    env = environ or os.environ
    values: Dict[str, Any] = {}
    for key in keys:
        env_key = prefix + key.upper()
        resolved = env_module.resolve_env_key(
            env_key,
            case_insensitive=case_insensitive,
            environ=env,
        )
        if resolved is None:
            continue
        values[key] = parse_env_value(env.get(resolved, ''))
    return values
