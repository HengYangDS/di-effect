"""Repo optional requirement group helpers (SSOT).

Responsibility: Load ``tool.di_effect.optional_requirements_*`` config from root pyproject.
Usage: Import load_optional_requirement_groups_config()/load_optional_requirement_constraints_config().
Boundary: Reads root pyproject.toml only; no writes or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.root_pyproject import find_repo_pyproject_value
from di_effect_tooling.repo.root_pyproject import require_repo_pyproject_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OptionalRequirementConstraintsConfig',
    'OptionalRequirementGroupsConfig',
    'load_optional_requirement_constraints_config',
    'load_optional_requirement_groups_config',
]

# ============================================================================
# Types
# ============================================================================


@frozen
class OptionalRequirementGroupsConfig:
    """Normalized optional requirement group config."""

    pydantic2_extras: Tuple[str, ...]
    pydantic1_exclude_extras: Tuple[str, ...]
    pydantic2_include: Tuple[str, ...]
    pydantic1_exclude: Tuple[str, ...]
    pydantic2_profiles: Dict[str, Tuple[str, ...]]


@frozen
class OptionalRequirementConstraintsConfig:
    """Normalized optional requirement constraint config."""

    pydantic1: Tuple[str, ...]
    pydantic2: Tuple[str, ...]


# ============================================================================
# Private Helpers
# ============================================================================


def _require_mapping(value: object, message: str) -> Dict[str, object]:
    """Return the mapping value or raise."""
    if not isinstance(value, dict):
        raise TypeError(message)
    return value


def _require_str_tuple(value: object, message: str) -> Tuple[str, ...]:
    """Return the string tuple value or raise."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError(message)
    return tuple(value)


def _normalize_constraints(value: object, message: str) -> Tuple[str, ...]:
    """Return normalized optional requirement constraints."""
    return tuple(item.strip() for item in _require_str_tuple(value, message) if item.strip())


def _load_optional_requirement_groups_section(root: Path) -> Dict[str, object]:
    """Return the raw ``tool.di_effect.optional_requirements_groups`` section."""
    return require_repo_pyproject_mapping(
        root,
        path=('tool', 'di_effect', 'optional_requirements_groups'),
        message='pyproject.toml optional requirements groups section is missing or invalid',
    )


def _load_optional_requirement_constraints_section(root: Path) -> object:
    """Return the raw ``tool.di_effect.optional_requirements_constraints`` section."""
    return find_repo_pyproject_value(
        root,
        path=('tool', 'di_effect', 'optional_requirements_constraints'),
    )


# ============================================================================
# Public API
# ============================================================================


def load_optional_requirement_groups_config(root: Path) -> OptionalRequirementGroupsConfig:
    """Return normalized optional requirement group config."""
    current = _load_optional_requirement_groups_section(root)
    pydantic2_profiles = current.get('pydantic2_profiles') or {}
    if not isinstance(pydantic2_profiles, dict):
        raise TypeError('pyproject.toml pydantic2_profiles must be a table of string lists')

    profiles: Dict[str, Tuple[str, ...]] = {}
    for profile, extras in pydantic2_profiles.items():
        if not isinstance(profile, str) or not profile.strip():
            raise TypeError('pyproject.toml pydantic2_profiles keys must be non-empty strings')
        profiles[profile] = _require_str_tuple(
            extras,
            'pyproject.toml pydantic2_profiles values must be lists of strings',
        )

    return OptionalRequirementGroupsConfig(
        pydantic2_extras=_require_str_tuple(
            current.get('pydantic2_extras') or [],
            'pyproject.toml pydantic2_extras must be a list of strings',
        ),
        pydantic1_exclude_extras=_require_str_tuple(
            current.get('pydantic1_exclude_extras') or [],
            'pyproject.toml pydantic1_exclude_extras must be a list of strings',
        ),
        pydantic2_include=_require_str_tuple(
            current.get('pydantic2_include') or [],
            'pyproject.toml pydantic2_include must be a list of strings',
        ),
        pydantic1_exclude=_require_str_tuple(
            current.get('pydantic1_exclude') or [],
            'pyproject.toml pydantic1_exclude must be a list of strings',
        ),
        pydantic2_profiles=profiles,
    )


<<<<<<< HEAD
def load_optional_requirement_constraints_config(root: Path) -> OptionalRequirementConstraintsConfig:
||||||| cdf0a5b61
=======
def load_optional_requirement_constraints_config(
    root: Path,
) -> OptionalRequirementConstraintsConfig:
>>>>>>> dev
    """Return normalized optional requirement constraints config."""
    current = _load_optional_requirement_constraints_section(root)
    if current is None:
        return OptionalRequirementConstraintsConfig(pydantic1=(), pydantic2=())
    current = _require_mapping(
        current,
        'pyproject.toml optional requirements constraints section is invalid',
    )
    return OptionalRequirementConstraintsConfig(
        pydantic1=_normalize_constraints(
            current.get('pydantic1') or [],
            'pyproject.toml optional requirements constraints pydantic1 must be a list of strings',
        ),
        pydantic2=_normalize_constraints(
            current.get('pydantic2') or [],
            'pyproject.toml optional requirements constraints pydantic2 must be a list of strings',
        ),
    )
