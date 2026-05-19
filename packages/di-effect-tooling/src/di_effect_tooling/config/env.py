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
from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path

import di_effect_core.config.env as env_module
from di_effect_stdlib.constants.bools import STR_TO_BOOL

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
    path: Path | None,
    *,
    prefix: str = DEFAULT_ENV_PREFIX,
    fallback: str = DEFAULT_ENV_FALLBACK,
) -> str | None:
    """Derive the config env prefix from a path."""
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
    """Return the default environment prefix when no path is available."""
    return prefix + fallback + '_'


def parse_env_value(raw: str | None) -> object:
    """Parse an environment value into a native type."""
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
    environ: Mapping[str, str] | None = None,
    case_insensitive: bool = False,
) -> list[str]:
    """Collect config keys from the environment."""
    env = environ or os.environ
    keys: list[str] = []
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
    environ: Mapping[str, str] | None = None,
    case_insensitive: bool = False,
) -> dict[str, object]:
    """Resolve environment overrides for config keys."""
    env = environ or os.environ
    values: dict[str, object] = {}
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
