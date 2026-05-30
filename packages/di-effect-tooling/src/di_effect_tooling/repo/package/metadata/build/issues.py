"""Package build-target issue collectors.

Responsibility: compare resolved Hatch build-target tables against tracked package policy.
Usage: import from package build-target validation helpers.
Boundary: policy comparison only; no pyproject walking or CLI reporting.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.package.metadata.build.policy import PackageBuildTargetsPolicy
from di_effect_tooling.repo.package.metadata.build.tables import PackageBuildTargetTables
from di_effect_tooling.repo.package.metadata.build.tables import as_list
from di_effect_tooling.repo.package.metadata.build.tables import as_string_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def collect_wheel_target_issues(
    tables: PackageBuildTargetTables,
    *,
    module_name: str,
    rel_path: str,
    policy: PackageBuildTargetsPolicy,
) -> list[str]:
    """Return wheel-target issues for one package."""
    include = as_list(tables.wheel.get('include'))
    sources = as_list(tables.wheel.get('sources'))
    force_include = as_string_mapping(tables.wheel.get('force-include'))
    expected_sources = list(policy.expected_sources)
    expected_force_include = dict(policy.expected_force_include)
    expected_include = _expected_include(module_name, policy=policy)

    issues: list[str] = []
    _append_list_issue(
        issues,
        rel_path=rel_path,
        field='wheel.include',
        actual=include,
        expected=expected_include,
    )
    _append_list_issue(
        issues,
        rel_path=rel_path,
        field='wheel.sources',
        actual=sources,
        expected=expected_sources,
    )
    _append_mapping_issue(
        issues,
        rel_path=rel_path,
        field='wheel.force-include',
        actual=force_include,
        expected=expected_force_include,
    )
    return issues


def collect_sdist_target_issues(
    tables: PackageBuildTargetTables,
    *,
    rel_path: str,
    policy: PackageBuildTargetsPolicy,
) -> list[str]:
    """Return sdist-target issues for one package."""
    sdist = mapping_or_empty(tables.targets.get('sdist'))
    if not sdist:
        return [f'{rel_path}: missing [tool.hatch.build.targets.sdist] table']

    issues: list[str] = []
    _append_mapping_issue(
        issues,
        rel_path=rel_path,
        field='sdist.force-include',
        actual=as_string_mapping(sdist.get('force-include')),
        expected=dict(policy.expected_force_include),
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _expected_include(module_name: str, *, policy: PackageBuildTargetsPolicy) -> list[str]:
    return [f'{policy.expected_include_prefix}{module_name}']


def _append_list_issue(
    errors: list[str],
    *,
    rel_path: str,
    field: str,
    actual: list[str] | None,
    expected: list[str],
) -> None:
    if actual is None:
        errors.append(f'{rel_path}: {field} must be a list of strings')
        return
    if actual != expected:
        errors.append(f'{rel_path}: {field} {actual!r} != {expected!r}')


def _append_mapping_issue(
    errors: list[str],
    *,
    rel_path: str,
    field: str,
    actual: dict[str, str] | None,
    expected: dict[str, str],
) -> None:
    if actual is None:
        errors.append(f'{rel_path}: {field} must be a string mapping')
        return
    if actual != expected:
        errors.append(f'{rel_path}: {field} {actual!r} != {expected!r}')
