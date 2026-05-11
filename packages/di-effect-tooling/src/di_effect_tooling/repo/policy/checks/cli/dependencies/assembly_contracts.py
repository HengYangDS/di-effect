"""Assembly-dependency contract CLI.

Responsibility: validate tracked internal package dependencies against the canonical assembly
dependency policy.
Usage: invoke via `di-effect repo check dependencies assembly-contracts`.
Boundary: reads package metadata and emits one structured validation report; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

import di_effect_tooling.repo.policy.contracts.dependencies.assembly as assembly_dependency_policy
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.packaging.project_dependencies import collect_project_requirements
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.policy.topology.loading import PackageTopologyRecord
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_policy
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Assembly dependency contracts'

# ============================================================================
# Private Helpers
# ============================================================================


def _allowed_dependency_map() -> Dict[str, Set[str]]:
    return {
        assembly: set(dependencies)
        for assembly, dependencies in (
            assembly_dependency_policy.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES.items()
        )
    }


def _package_topology_by_name() -> Dict[str, PackageTopologyRecord]:
    return load_package_topology_policy().by_name


def _package_source_label(package: PackageRecord, root: Optional[Path] = None) -> str:
    if root is None:
        return package.pyproject_path.as_posix()
    try:
        return package.pyproject_path.relative_to(root).as_posix()
    except ValueError:
        return package.pyproject_path.as_posix()


def _collect_dependency_names(
    package: PackageRecord,
    *,
    source_label: str = 'project',
) -> Set[str]:
    names: Set[str] = set()
    for requirement in collect_project_requirements(
        package.project,
        source_label=source_label,
        include_optional=True,
    ):
        name = parse_requirement_name(requirement)
        if not name:
            continue
        names.add(name)
    return names


def _collect_internal_dependencies(
    package: PackageRecord,
    *,
    source_label: str = 'project',
) -> Set[str]:
    return {
        name
        for name in _collect_dependency_names(package, source_label=source_label)
        if name.startswith('di-effect-')
    }


def _raw_python_portability_provider_dependencies(
    package: PackageRecord,
    *,
    source_label: str = 'project',
) -> List[str]:
    names = _collect_dependency_names(package, source_label=source_label)
    return sorted(
        name
        for name in names
        if name in PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP
        and PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP[name][0] != package.name
    )


def _render_raw_python_portability_provider_violation(
    package_name: str, dependencies: List[str]
) -> str:
    owner_packages = sorted(
        {
            PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP[name][0]
            for name in dependencies
        }
    )
    authorities = sorted(
        {
            PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP[name][1]
            for name in dependencies
        }
    )
    return (
        f'{package_name}: forbidden raw python-portability provider deps {dependencies} (owned by {owner_packages} via {authorities}; '
        'use the canonical python portability authority instead)'
    )


def _residue_dependency_violations(
    package_name: str,
    dependencies: Set[str],
    *,
    topology_by_name: Dict[str, PackageTopologyRecord],
) -> List[str]:
    package_row = topology_by_name.get(package_name)
    if package_row is None or package_row.disposition != 'keep':
        return []
    violations: List[str] = []
    for dependency_name in sorted(dependencies):
        dependency_row = topology_by_name.get(dependency_name)
        if dependency_row is None:
            continue
        if dependency_row.disposition not in {'fold', 'dissolve'}:
            continue
        if dependency_row.disposition == 'fold':
            violations.append(
                f'{package_name}: active package must not depend on folded residue {dependency_name!r}; '
                f'route through canonical host {dependency_row.target!r}'
            )
            continue
        violations.append(
            f'{package_name}: active package must not depend on dissolving residue {dependency_name!r}; '
            'redistribute through canonical shared or subject hosts first'
        )
    return violations


def _contract_topology_violations(
    allowed_map: Dict[str, Set[str]],
    *,
    topology_by_name: Dict[str, PackageTopologyRecord],
) -> List[str]:
    violations: List[str] = []
    for assembly_name in sorted(allowed_map):
        assembly_row = topology_by_name.get(assembly_name)
        if assembly_row is None:
            violations.append(
                f'{assembly_name}: assembly dependency contract row references unknown or retired package'
            )
            continue
        for dependency_name in sorted(allowed_map[assembly_name]):
            dependency_row = topology_by_name.get(dependency_name)
            if dependency_row is None:
                violations.append(
                    f'{assembly_name}: assembly dependency contract references unknown or retired package {dependency_name!r}'
                )
                continue
            if assembly_row.disposition != 'keep':
                continue
            if dependency_row.disposition == 'fold':
                violations.append(
                    f'{assembly_name}: active package must not allow folded residue {dependency_name!r} in assembly contracts; '
                    f'route through canonical host {dependency_row.target!r}'
                )
                continue
            if dependency_row.disposition == 'dissolve':
                violations.append(
                    f'{assembly_name}: active package must not allow dissolving residue {dependency_name!r} in assembly '
                    'contracts; redistribute through canonical shared or subject hosts first'
                )
    return violations


def _failure_report_sections(
    *,
    package_count: int,
    policy_violations: List[str],
    missing_contracts: List[str],
    stale_contracts: List[str],
    dependency_violations: List[str],
) -> List[dict]:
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
                bullets=[f'missing contract row: {name}' for name in missing_contracts],
            )
        )
    if stale_contracts:
        sections.append(
            section_payload(
                'Stale contracts',
                bullets=[f'stale contract row: {name}' for name in stale_contracts],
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
    root = repo_root()
    allowed_map = _allowed_dependency_map()
    topology_by_name = _package_topology_by_name()
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE
    seen_packages = set()

    dependency_violations: List[str] = []
    policy_violations: List[str] = _contract_topology_violations(
        allowed_map,
        topology_by_name=topology_by_name,
    )
    missing_contracts: List[str] = []

    try:
        for package in packages:
            package_name = package.name
            seen_packages.add(package_name)
            source_label = _package_source_label(package, root)

            internal = _collect_internal_dependencies(package, source_label=source_label)
            internal.discard(package_name)

            forbidden = _raw_python_portability_provider_dependencies(
                package, source_label=source_label
            )
            if forbidden:
                policy_violations.append(
                    _render_raw_python_portability_provider_violation(package_name, forbidden)
                )
            policy_violations.extend(
                _residue_dependency_violations(
                    package_name,
                    internal,
                    topology_by_name=topology_by_name,
                )
            )

            allowed = allowed_map.get(package_name)
            if allowed is None:
                missing_contracts.append(package_name)
                continue

            extra = sorted(dep for dep in internal if dep not in allowed)
            if extra:
                dependency_violations.append(
                    f'{package_name}: unexpected internal deps {extra} (allowed {sorted(allowed)})'
                )
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    stale_contracts = sorted(package for package in allowed_map if package not in seen_packages)

    failed = bool(
        policy_violations or missing_contracts or stale_contracts or dependency_violations
    )
    return emit_structured_check_outcome(
        CHECK_TITLE,
        failed=failed,
        sections=(
            _failure_report_sections(
                package_count=len(seen_packages),
                policy_violations=policy_violations,
                missing_contracts=sorted(missing_contracts),
                stale_contracts=stale_contracts,
                dependency_violations=dependency_violations,
            )
            if failed
            else ()
        ),
        report_type='assembly_dependency_contracts',
        success_detail=f'validated {len(seen_packages)} package contract(s)',
        failure_title='Assembly Dependency Contracts',
    )


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('repo.check.dependencies.assembly-contracts'),
) -> int:
    """CLI entrypoint."""
    return run_no_arg_check_cli(
        CHECK_TITLE,
        argv,
        usage=command_name,
        description='Validate internal package dependencies against assembly dependency contracts.',
        run_check=_run,
    )
