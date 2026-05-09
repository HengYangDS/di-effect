"""Profile-default source helpers.

Responsibility: load profile override files and env-backed default sources.
Usage: import source resolvers from di_effect_tooling.repo.runtime.profile_defaults.sources.
Boundary: no package-specific default tables or coercion policy.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.env.files import load_repo_env_values
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def optional_profile_text(value: object) -> Optional[str]:
    """Normalize one profile string field to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def optional_profile_int(value: object, *, field: str) -> Optional[int]:
    """Normalize one profile integer field to ``None`` when blank."""
    text = str(value or '').strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f'{field} must be an integer string or blank') from exc


def optional_profile_bool(value: object, *, field: str) -> Optional[bool]:
    """Normalize one profile boolean field, with ``auto`` treated as unset."""
    text = str(value or '').strip().lower()
    if not text or text == 'auto':
        return None
    if text in {'1', 'true', 'yes', 'on'}:
        return True
    if text in {'0', 'false', 'no', 'off'}:
        return False
    raise ValueError(f'{field} must be one of: auto, true, false')


def required_profile_bool(value: object, *, field: str) -> bool:
    """Normalize one required profile boolean field."""
    resolved = optional_profile_bool(value, field=field)
    if resolved is None:
        raise ValueError(f'{field} must be true or false')
    return resolved


def load_repo_env_defaults() -> Dict[str, str]:
    """Load tracked repo env defaults for fallback resolution."""
    try:
        loaded = load_repo_env_values(repo_root())
    except (OSError, TypeError, ValueError):
        return {}
    return {str(key): str(value) for key, value in loaded.items()}


def resolve_profile_override_path(*, env_key: str, default_rel: Path) -> Optional[Path]:
    """Resolve the active override-profile path, if any."""
    raw = optional_profile_text(os.environ.get(env_key))
    if raw is not None:
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = Path.cwd().resolve() / candidate
        return candidate.resolve()
    candidate = (repo_root() / default_rel).resolve()
    return candidate if candidate.is_file() else None


def load_profile_override_defaults(*, env_key: str, default_rel: Path) -> Dict[str, object]:
    """Load only the override defaults table for precedence decisions."""
    path = resolve_profile_override_path(env_key=env_key, default_rel=default_rel)
    if path is None or not path.is_file():
        return {}
    try:
        payload = load_toml_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return {}
    defaults = payload.get('defaults')
    return mapping_or_empty(defaults)


def env_default_value(
    *env_keys: Optional[str],
    repo_env: Optional[Mapping[str, str]] = None,
) -> Optional[str]:
    """Resolve one env-backed default from process env or tracked repo env."""
    active_keys = [str(key) for key in env_keys if key]
    for env_key in active_keys:
        env_value = optional_profile_text(os.environ.get(env_key))
        if env_value is not None:
            return env_value
    active_repo_env = {} if repo_env is None else repo_env
    for env_key in active_keys:
        repo_value = optional_profile_text(active_repo_env.get(env_key))
        if repo_value is not None:
            return repo_value
    return None
