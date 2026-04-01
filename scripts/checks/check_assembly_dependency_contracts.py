"""Validate internal package dependencies against assembly dependency contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES,
)
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP,
)
from di_effect_tooling.repo.packages import iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _iter_pyproject_paths(root: Path) -> Iterable[Path]:
    """Iterate package pyproject paths."""
    return iter_package_pyprojects(root)


def _allowed_dependency_map() -> Dict[str, Set[str]]:
    """Return assembly -> allowed internal dependency names."""
    return {
        assembly: set(dependencies)
        for assembly, dependencies in ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES.items()
    }


def _collect_dependency_names(project: Dict[str, object]) -> Set[str]:
    """Collect declared dependency names from project metadata."""
    dependencies = list(project.get('dependencies', []) or [])
    optional = project.get('optional-dependencies', {}) or {}
    for entries in optional.values():
        dependencies.extend(entries or [])

    names: Set[str] = set()
    for requirement in dependencies:
        name = parse_requirement_name(requirement)
        if not name:
            continue
        names.add(name)
    return names


def _collect_internal_dependencies(project: Dict[str, object]) -> Set[str]:
    """Collect declared internal package dependencies."""
    return {name for name in _collect_dependency_names(project) if name.startswith('di-effect-')}


def _raw_compat_provider_dependencies(
    package_name: str,
    project: Dict[str, object],
) -> List[str]:
    """Return raw compat-provider dependencies declared outside their owner package."""
    names = _collect_dependency_names(project)
    return sorted(
        name
        for name in names
        if name in COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP
        and COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP[name][0] != package_name
    )


def _render_raw_compat_provider_violation(package_name: str, dependencies: List[str]) -> str:
    """Render one raw compat-provider dependency ownership violation."""
    owner_packages = sorted(
        {
            COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP[name][0]
            for name in dependencies
        }
    )
    authorities = sorted(
        {
            COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP[name][1]
            for name in dependencies
        }
    )
    return (
        '{0}: forbidden raw compat-provider deps {1} (owned by {2} via {3}; '
        'use the canonical compat authority instead)'
    ).format(
        package_name,
        dependencies,
        owner_packages,
        authorities,
    )


def _render_failure_report(
    *,
    package_count: int,
    policy_violations: List[str],
    missing_contracts: List[str],
    stale_contracts: List[str],
    dependency_violations: List[str],
) -> str:
    """Render one structured assembly dependency failure report."""
    return render_report_payload(
        'Assembly Dependency Contracts',
        _failure_report_sections(
            package_count=package_count,
            policy_violations=policy_violations,
            missing_contracts=missing_contracts,
            stale_contracts=stale_contracts,
            dependency_violations=dependency_violations,
        ),
    )


def _failure_report_sections(
    *,
    package_count: int,
    policy_violations: List[str],
    missing_contracts: List[str],
    stale_contracts: List[str],
    dependency_violations: List[str],
) -> List[dict]:
    """Return structured assembly dependency failure-report sections."""
    issue_count = (
        len(policy_violations)
        + len(missing_contracts)
        + len(stale_contracts)
        + len(dependency_violations)
    )
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Packages', package_count),
                ('Issues', issue_count),
                ('Policy violations', len(policy_violations)),
                ('Missing contracts', len(missing_contracts)),
                ('Stale contracts', len(stale_contracts)),
                ('Dependency violations', len(dependency_violations)),
            ],
        )
    ]
    if policy_violations:
        sections.append(section_payload('Policy violations', bullets=policy_violations))
    if missing_contracts:
        sections.append(
            section_payload(
                'Missing contracts',
                bullets=['missing contract row: {0}'.format(name) for name in missing_contracts],
            )
        )
    if stale_contracts:
        sections.append(
            section_payload(
                'Stale contracts',
                bullets=['stale contract row: {0}'.format(name) for name in stale_contracts],
            )
        )
    if dependency_violations:
        sections.append(section_payload('Dependency violations', bullets=dependency_violations))
    sections.append(
        section_payload(
            'Guidance',
            body=[
                'Update the assembly dependency contract policy or package dependency declarations so internal dependencies match the tracked allowlist.'
            ],
        )
    )
    return sections


def _run() -> int:
    """Execute the assembly dependency contract check."""
    root = repo_root()
    allowed_map = _allowed_dependency_map()
    seen_packages = set()

    dependency_violations: List[str] = []
    policy_violations: List[str] = []
    missing_contracts: List[str] = []

    try:
        for pyproject in _iter_pyproject_paths(root):
            data = load_pyproject(pyproject)
            project = data.get('project', {})
            package_name = project.get('name')
            if not package_name:
                continue
            seen_packages.add(package_name)

            internal = _collect_internal_dependencies(project)
            internal.discard(package_name)

            forbidden = _raw_compat_provider_dependencies(package_name, project)
            if forbidden:
                policy_violations.append(
                    _render_raw_compat_provider_violation(package_name, forbidden)
                )

            allowed = allowed_map.get(package_name)
            if allowed is None:
                missing_contracts.append(package_name)
                continue

            extra = sorted(dep for dep in internal if dep not in allowed)
            if extra:
                dependency_violations.append(
                    '{0}: unexpected internal deps {1} (allowed {2})'.format(
                        package_name,
                        extra,
                        sorted(allowed),
                    )
                )
    except (OSError, ValueError, RuntimeError) as exc:
        emit_check_error('Assembly dependency contracts', reason=str(exc))
        return 2

    stale_contracts = sorted(package for package in allowed_map if package not in seen_packages)

    if policy_violations or missing_contracts or stale_contracts or dependency_violations:
        report_sections = _failure_report_sections(
            package_count=len(seen_packages),
            policy_violations=policy_violations,
            missing_contracts=sorted(missing_contracts),
            stale_contracts=stale_contracts,
            dependency_violations=dependency_violations,
        )
        emit_report(
            render_report_payload('Assembly Dependency Contracts', report_sections),
            level='error',
            report_type='assembly_dependency_contracts',
            report_title='Assembly Dependency Contracts',
            report_sections=report_sections,
        )
        return 1

    emit_check_success(
        'Assembly dependency contracts',
        detail='validated {0} package contract(s)'.format(len(seen_packages)),
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return _run()


if __name__ == '__main__':
    raise SystemExit(main())
