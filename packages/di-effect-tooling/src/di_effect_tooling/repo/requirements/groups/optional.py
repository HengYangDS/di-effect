"""Repo optional requirement group helpers (SSOT).

Responsibility: Load ``tool.di_effect.optional_requirements_*`` config from root pyproject.
Usage: Import load_optional_requirement_groups_config()/load_optional_requirement_constraints_config().
Boundary: Reads root pyproject.toml only; no writes or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from attrs import frozen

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

    profiles: dict[str, tuple[str, ...]]
    profile_roles: dict[str, str]


@frozen
class OptionalRequirementConstraintsConfig:
    """Normalized optional requirement constraint config."""

    pydantic: tuple[str, ...]


def load_optional_requirement_groups_config(root: Path) -> OptionalRequirementGroupsConfig:
    """Return normalized optional requirement group config."""
    current = _load_optional_requirement_groups_section(root)
    profiles_value = current.get('profiles') or {}
    profiles_value = require_pyproject_mapping_value(
        profiles_value,
        message='pyproject.toml optional requirements profiles must be a table of string lists',
    )

    profiles: dict[str, tuple[str, ...]] = {}
    for profile, extras in profiles_value.items():
        if not isinstance(profile, str) or not profile.strip():
            raise TypeError(
                'pyproject.toml optional requirements profile keys must be non-empty strings'
            )
        profiles[profile] = require_pyproject_str_tuple(
            extras,
            message='pyproject.toml optional requirements profile values must be lists of strings',
        )

    profile_roles = _load_profile_roles(current, profiles)

    return OptionalRequirementGroupsConfig(profiles=profiles, profile_roles=profile_roles)


def load_optional_requirement_constraints_config(
    root: Path,
) -> OptionalRequirementConstraintsConfig:
    """Return normalized optional requirement constraints config."""
    current = _load_optional_requirement_constraints_section(root)
    if current is None:
        return OptionalRequirementConstraintsConfig(pydantic=())
    current = require_pyproject_mapping_value(
        current,
        message='pyproject.toml optional requirements constraints section is invalid',
    )
    return OptionalRequirementConstraintsConfig(
        pydantic=require_pyproject_str_tuple(
            current.get('pydantic') or [],
            message=(
                'pyproject.toml optional requirements constraints pydantic '
                'must be a list of strings'
            ),
            strip=True,
            drop_empty=True,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_optional_requirement_groups_section(root: Path) -> dict[str, object]:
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


def _load_profile_roles(
    current: dict[str, object],
    profiles: dict[str, tuple[str, ...]],
) -> dict[str, str]:
    roles_value = require_pyproject_mapping_value(
        current.get('profile_roles') or {},
        message='pyproject.toml optional requirements profile_roles must be a table of strings',
    )
    roles: dict[str, str] = {}
    for profile, role in roles_value.items():
        if not isinstance(profile, str) or not profile.strip():
            raise TypeError(
                'pyproject.toml optional requirements profile_roles keys must be non-empty strings'
            )
        if not isinstance(role, str) or not role.strip():
            raise TypeError(
                'pyproject.toml optional requirements profile_roles values must be non-empty strings'
            )
        roles[profile] = role.strip()

    missing = sorted(set(profiles) - set(roles))
    extra = sorted(set(roles) - set(profiles))
    if missing:
        raise TypeError(
            'pyproject.toml optional requirements profile_roles missing profiles: '
            + ', '.join(missing)
        )
    if extra:
        raise TypeError(
            'pyproject.toml optional requirements profile_roles unknown profiles: '
            + ', '.join(extra)
        )
    return roles
