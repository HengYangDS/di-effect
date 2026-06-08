"""Hosted optional Pydantic CI smoke validation.

Responsibility: prove hosted optional Pydantic smoke jobs match optional requirement profiles.
Usage: import check_hosted_optional_pydantic_smoke_surfaces from CI runtime policy checks.
Boundary: read-only hosted CI YAML and root optional-requirement profile inspection.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import Any
from typing import cast

import yaml

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.packaging.pyproject_io import load_pyproject

# ============================================================================
# Types and Constants
# ============================================================================

type YamlMap = dict[str, Any]

# ============================================================================
# Public API
# ============================================================================


def check_hosted_optional_pydantic_smoke_surfaces(
    issues: list[str],
    root: Path,
    *,
    gitlab_surfaces: tuple[Path, ...],
    github_surfaces: tuple[Path, ...],
) -> None:
    """Append hosted optional Pydantic smoke job issues."""
    profiles = _pydantic_profile_names(root)
    for rel_path in gitlab_surfaces:
        check_gitlab_optional_pydantic_smoke_jobs(
            issues,
            rel_path,
            _read_yaml_mapping(root / rel_path),
            profiles=profiles,
        )
    for rel_path in github_surfaces:
        check_github_optional_pydantic_smoke_jobs(
            issues,
            rel_path,
            _read_yaml_mapping(root / rel_path),
            profiles=profiles,
        )


def check_gitlab_optional_pydantic_smoke_jobs(
    issues: list[str],
    rel_path: Path,
    payload: YamlMap,
    *,
    profiles: tuple[str, ...],
) -> None:
    """Append GitLab optional Pydantic smoke job issues."""
    variables = _mapping(payload.get('variables'))
    if variables.get('ENABLE_PYDANTIC_PROFILES') != '0':
        issues.append(f'{rel_path}: variables.ENABLE_PYDANTIC_PROFILES must default to 0')
    if 'ENABLE_PYDANTIC2_PROFILES' in variables:
        issues.append(f'{rel_path}: retired variable ENABLE_PYDANTIC2_PROFILES must not exist')

    base_job = _mapping(payload.get('tests-pydantic'))
    if _GITLAB_BASE_SMOKE not in _joined_lines(base_job.get('script')):
        issues.append(f'{rel_path}: tests-pydantic must run the base optional pydantic smoke')

    profile_job = _mapping(payload.get('tests-pydantic-profiles'))
    matrix_profiles = _gitlab_matrix_values(profile_job, 'PROFILE')
    if matrix_profiles != list(profiles):
        issues.append(
            f'{rel_path}: tests-pydantic-profiles matrix PROFILE must be ' + ', '.join(profiles)
        )
    if _GITLAB_PROFILE_SMOKE not in _joined_lines(profile_job.get('script')):
        issues.append(
            f'{rel_path}: tests-pydantic-profiles must run profile optional pydantic smoke'
        )
    if '$ENABLE_PYDANTIC_PROFILES == "1"' not in _joined_lines(profile_job.get('rules')):
        issues.append(
            f'{rel_path}: tests-pydantic-profiles rules must use ENABLE_PYDANTIC_PROFILES'
        )


def check_github_optional_pydantic_smoke_jobs(
    issues: list[str],
    rel_path: Path,
    payload: YamlMap,
    *,
    profiles: tuple[str, ...],
) -> None:
    """Append GitHub optional Pydantic smoke job issues."""
    jobs = _mapping(payload.get('jobs'))
    base_job = _mapping(jobs.get('tests-pydantic'))
    if _GITHUB_BASE_SMOKE not in _joined_github_runs(base_job):
        issues.append(f'{rel_path}: tests-pydantic must run the base optional pydantic smoke')

    profile_job = _mapping(jobs.get('tests-pydantic-profiles'))
    matrix_profiles = _github_strategy_values(profile_job, 'profile')
    if matrix_profiles != list(profiles):
        issues.append(
            f'{rel_path}: tests-pydantic-profiles matrix profile must be ' + ', '.join(profiles)
        )
    if _GITHUB_PROFILE_SMOKE not in _joined_github_runs(profile_job):
        issues.append(
            f'{rel_path}: tests-pydantic-profiles must run profile optional pydantic smoke'
        )
    if str(profile_job.get('if') or '') != "${{ vars.ENABLE_PYDANTIC_PROFILES == '1' }}":
        issues.append(f'{rel_path}: tests-pydantic-profiles must use ENABLE_PYDANTIC_PROFILES')


# ============================================================================
# Private Helpers
# ============================================================================


def _gitlab_matrix_values(job: Mapping[str, object], key: str) -> list[str]:
    parallel = _mapping(job.get('parallel'))
    matrix = parallel.get('matrix')
    if not isinstance(matrix, list):
        return []
    values: list[str] = []
    for raw_item in matrix:
        item = _mapping(raw_item)
        value = item.get(key)
        if isinstance(value, str):
            values.append(value)
    return values


def _github_strategy_values(job: Mapping[str, object], key: str) -> list[str]:
    strategy = _mapping(job.get('strategy'))
    matrix = _mapping(strategy.get('matrix'))
    values = matrix.get(key)
    if not isinstance(values, list):
        return []
    return [value for value in values if isinstance(value, str)]


def _joined_github_runs(job: Mapping[str, object]) -> str:
    steps = job.get('steps')
    if not isinstance(steps, list):
        return ''
    return '\n'.join(str(_mapping(step).get('run') or '') for step in steps)


def _read_yaml_mapping(path: Path) -> YamlMap:
    payload = yaml.safe_load(read_text(path, encoding='utf-8'))
    if not isinstance(payload, dict):
        raise TypeError(f'{path}: expected YAML mapping')
    return cast('YamlMap', payload)


def _mapping(value: object) -> YamlMap:
    if isinstance(value, dict):
        return cast('YamlMap', value)
    return {}


def _joined_lines(value: object) -> str:
    if isinstance(value, list):
        return '\n'.join(str(item) for item in value)
    return str(value or '')


def _pydantic_profile_names(root: Path) -> tuple[str, ...]:
    pyproject = load_pyproject(root / 'pyproject.toml')
    tool = _mapping(pyproject.get('tool'))
    di_effect = _mapping(tool.get('di_effect'))
    groups = _mapping(di_effect.get('optional_requirements_groups'))
    profiles = _mapping(groups.get('profiles'))
    return tuple(name for name in profiles if isinstance(name, str))


# ============================================================================
# Module State
# ============================================================================

_GITLAB_BASE_SMOKE = (
    'sh .config/ci/scripts/run_optional_pydantic_smoke.sh optional-pydantic '
    '.config/requirements/requirements-optional-pydantic.lock'
)
_GITLAB_PROFILE_SMOKE = (
    'sh .config/ci/scripts/run_optional_pydantic_smoke.sh optional-pydantic-${PROFILE} '
    '.config/requirements/requirements-optional-pydantic-${PROFILE}.lock'
)
_GITHUB_BASE_SMOKE = _GITLAB_BASE_SMOKE
_GITHUB_PROFILE_SMOKE = (
    'sh .config/ci/scripts/run_optional_pydantic_smoke.sh '
    'optional-pydantic-${{ matrix.profile }} '
    '.config/requirements/requirements-optional-pydantic-${{ matrix.profile }}.lock'
)
