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

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.config.pyproject import find_repo_pyproject_value
from di_effect_tooling.repo.config.pyproject import require_pyproject_mapping_value
from di_effect_tooling.repo.config.pyproject import require_pyproject_str_tuple
from di_effect_tooling.repo.config.pyproject import require_repo_pyproject_mapping

# ============================================================================
# Public API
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


def load_optional_requirement_groups_config(root: Path) -> OptionalRequirementGroupsConfig:
    """Return normalized optional requirement group config."""
    current = _load_optional_requirement_groups_section(root)
    pydantic2_profiles = current.get('pydantic2_profiles') or {}
    pydantic2_profiles = require_pyproject_mapping_value(
        pydantic2_profiles,
        message='pyproject.toml pydantic2_profiles must be a table of string lists',
    )

    profiles: Dict[str, Tuple[str, ...]] = {}
    for profile, extras in pydantic2_profiles.items():
        if not isinstance(profile, str) or not profile.strip():
            raise TypeError('pyproject.toml pydantic2_profiles keys must be non-empty strings')
        profiles[profile] = require_pyproject_str_tuple(
            extras,
            message='pyproject.toml pydantic2_profiles values must be lists of strings',
        )

    return OptionalRequirementGroupsConfig(
        pydantic2_extras=require_pyproject_str_tuple(
            current.get('pydantic2_extras') or [],
            message='pyproject.toml pydantic2_extras must be a list of strings',
        ),
        pydantic1_exclude_extras=require_pyproject_str_tuple(
            current.get('pydantic1_exclude_extras') or [],
            message='pyproject.toml pydantic1_exclude_extras must be a list of strings',
        ),
        pydantic2_include=require_pyproject_str_tuple(
            current.get('pydantic2_include') or [],
            message='pyproject.toml pydantic2_include must be a list of strings',
        ),
        pydantic1_exclude=require_pyproject_str_tuple(
            current.get('pydantic1_exclude') or [],
            message='pyproject.toml pydantic1_exclude must be a list of strings',
        ),
        pydantic2_profiles=profiles,
    )


def load_optional_requirement_constraints_config(
    root: Path,
) -> OptionalRequirementConstraintsConfig:
    """Return normalized optional requirement constraints config."""
    current = _load_optional_requirement_constraints_section(root)
    if current is None:
        return OptionalRequirementConstraintsConfig(pydantic1=(), pydantic2=())
    current = require_pyproject_mapping_value(
        current,
        message='pyproject.toml optional requirements constraints section is invalid',
    )
    return OptionalRequirementConstraintsConfig(
        pydantic1=require_pyproject_str_tuple(
            current.get('pydantic1') or [],
            message=(
                'pyproject.toml optional requirements constraints pydantic1 '
                'must be a list of strings'
            ),
            strip=True,
            drop_empty=True,
        ),
        pydantic2=require_pyproject_str_tuple(
            current.get('pydantic2') or [],
            message=(
                'pyproject.toml optional requirements constraints pydantic2 '
                'must be a list of strings'
            ),
            strip=True,
            drop_empty=True,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_optional_requirement_groups_section(root: Path) -> Dict[str, object]:
    return require_repo_pyproject_mapping(
        root,
        path=('tool', 'di_effect', 'optional_requirements_groups'),
        message='pyproject.toml optional requirements groups section is missing or invalid',
    )


def _load_optional_requirement_constraints_section(root: Path) -> object:
    return find_repo_pyproject_value(
        root,
        path=('tool', 'di_effect', 'optional_requirements_constraints'),
    )
