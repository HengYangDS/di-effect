"""Shared TOML policy loading helpers.

Responsibility: Provide standard policy path resolution and TOML loading.
Usage: Import helpers from policy modules under di_effect_tooling.repo.*.
Boundary: File IO only; no CLI/environment mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_toml_policy_default',
    'load_toml_policy_override',
    'load_toml_policy',
    'normalize_rel_path',
    'resolve_policy_path',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_rel_path(value: str) -> str:
    """Normalize a path token to POSIX relative form.

    Args:
        value (str): Raw path token.

    Returns:
        str: Normalized token.
    """
    token = value.replace('\\', '/').strip()
    if token.startswith('./'):
        token = token[2:]
    return token


def _resolve_default_policy_path(*, default_rel: Path) -> Path:
    """Resolve a default policy path by walking up from current working directory.

    Args:
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Path: Existing policy path when found, else cwd-relative candidate.
    """
    cwd = Path.cwd().resolve()
    for base in [cwd, *cwd.parents]:
        candidate = (base / default_rel).resolve()
        if candidate.is_file():
            return candidate
    return (cwd / default_rel).resolve()


def _load_toml_file(path: Path) -> Optional[dict]:
    """Load TOML file as dict payload.

    Args:
        path (Path): TOML file path.

    Returns:
        Optional[dict]: Parsed payload dict, or None when missing/invalid.
    """
    if not path.is_file():
        return None
    try:
        content = read_text(path, encoding='utf-8-sig')
        payload = tomllib.loads(content)
    except Exception:  # noqa: BLE001 - caller keeps module defaults on invalid policy files
        return None
    return payload if isinstance(payload, dict) else None


def resolve_policy_path(*, env_key: str, default_rel: Path) -> Path:
    """Resolve policy path from env override or repository default.

    Args:
        env_key (str): Environment variable key for override.
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Path: Resolved policy path.
    """
    raw = os.environ.get(env_key, '').strip()
    if raw:
        configured = Path(raw).expanduser()
        if configured.is_absolute():
            return configured.resolve()
        return (Path.cwd().resolve() / configured).resolve()

    return _resolve_default_policy_path(default_rel=default_rel)


def load_toml_policy_default(*, default_rel: Path) -> Optional[dict]:
    """Load default TOML policy payload from repository policy path.

    Args:
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Optional[dict]: Parsed payload dict, or None when missing/invalid.
    """
    path = _resolve_default_policy_path(default_rel=default_rel)
    return _load_toml_file(path)


def load_toml_policy_override(*, env_key: str) -> Optional[dict]:
    """Load TOML policy payload only from an environment override path.

    Args:
        env_key (str): Environment variable key for override path.

    Returns:
        Optional[dict]: Parsed payload dict, or None when unset/missing/invalid.
    """
    raw = os.environ.get(env_key, '').strip()
    if not raw:
        return None
    configured = Path(raw).expanduser()
    if not configured.is_absolute():
        configured = Path.cwd().resolve() / configured
    return _load_toml_file(configured.resolve())


def load_toml_policy(*, env_key: str, default_rel: Path) -> Optional[dict]:
    """Load TOML policy payload from resolved path.

    Args:
        env_key (str): Environment variable key for override.
        default_rel (Path): Default policy path relative to repo root.

    Returns:
        Optional[dict]: Parsed payload dict, or None when missing/invalid.
    """
    path = resolve_policy_path(env_key=env_key, default_rel=default_rel)
    return _load_toml_file(path)
