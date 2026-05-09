"""Policy loader path and permissive TOML helpers.

Responsibility: normalize repo-relative policy paths and load permissive TOML payloads.
Usage: import from policy modules that need baseline path resolution without strict validation.
Boundary: path resolution and permissive TOML loading only; no field coercion or schema enforcement.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional
from typing import Tuple

import di_effect_tooling.repo.paths.strings as repo_path_strings
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Public API
# ============================================================================


def normalize_rel_path(value: str) -> str:
    """Normalize one repo-relative path token to canonical POSIX form."""
    return repo_path_strings.normalize_rel_path(value)


def resolve_default_policy_path(*, default_rel: Path) -> Path:
    """Resolve a default policy path from the active checkout or package checkout."""
    cwd = Path.cwd().resolve()
    for base in _candidate_policy_roots(cwd):
        candidate = (base / default_rel).resolve()
        if candidate.is_file():
            return candidate
    return (cwd / default_rel).resolve()


def load_optional_toml_mapping(path: Path) -> Optional[dict]:
    """Load one TOML mapping payload when present and valid, otherwise return ``None``."""
    if not path.is_file():
        return None
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except (FileNotFoundError, OSError, TypeError, ValueError):
        return None


def resolve_policy_path(*, env_key: str, default_rel: Path) -> Path:
    """Resolve policy path from env override or repository default."""
    raw = os.environ.get(env_key, '').strip()
    if raw:
        configured = Path(raw).expanduser()
        if configured.is_absolute():
            return configured.resolve()
        return (Path.cwd().resolve() / configured).resolve()
    return resolve_default_policy_path(default_rel=default_rel)


def load_toml_policy_default(*, default_rel: Path) -> Optional[dict]:
    """Load default TOML policy payload from one repository policy path."""
    path = resolve_default_policy_path(default_rel=default_rel)
    return load_optional_toml_mapping(path)


def load_toml_policy_override(*, env_key: str) -> Optional[dict]:
    """Load TOML policy payload only from one environment override path."""
    raw = os.environ.get(env_key, '').strip()
    if not raw:
        return None
    configured = Path(raw).expanduser()
    if not configured.is_absolute():
        configured = Path.cwd().resolve() / configured
    return load_optional_toml_mapping(configured.resolve())


def load_toml_policy(*, env_key: str, default_rel: Path) -> Optional[dict]:
    """Load TOML policy payload from one resolved path."""
    path = resolve_policy_path(env_key=env_key, default_rel=default_rel)
    return load_optional_toml_mapping(path)


# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_policy_roots(cwd: Path) -> Tuple[Path, ...]:
    roots = [cwd, *cwd.parents]
    package_root = _resolve_package_checkout_root()
    if package_root is not None and package_root not in roots:
        roots.append(package_root)
    return tuple(roots)


def _resolve_package_checkout_root() -> Optional[Path]:
    current = Path(__file__).resolve()
    for candidate in (current.parent, *current.parents):
        if (candidate / '.config' / 'tooling').is_dir() and (
            candidate / 'pyproject.toml'
        ).is_file():
            return candidate
    return None
