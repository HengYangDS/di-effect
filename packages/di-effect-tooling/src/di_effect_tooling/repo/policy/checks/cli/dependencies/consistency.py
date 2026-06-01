"""Dependency-consistency CLI.

Responsibility: validate external dependency specifiers across tracked package metadata.
Usage: invoke via `di-effect repo check dependencies consistency`.
Boundary: package metadata scanning and report emission only; dependency inventory helpers stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.package.inventory.dependencies import collect_internal_package_names
from di_effect_tooling.repo.package.inventory.dependencies import extract_package_dependencies
from di_effect_tooling.repo.package.inventory.dependencies import (
    extract_package_optional_dependencies,
)
from di_effect_tooling.repo.package.inventory.dependencies import has_minimum_version
from di_effect_tooling.repo.package.inventory.dependencies import parse_dependency_requirement
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Dependency consistency'
Entry = tuple[str, str]
MarkerSet = set[str | None]
GroupMarkerUsage = dict[str, dict[str, dict[str, MarkerSet]]]
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.dependencies.consistency')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check dependency version consistency across tracked package metadata.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the dependency consistency check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_dependency_consistency_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_dependency_consistency_check(_args: object) -> int:
    root = repo_root()
    try:
        (
            package_count,
            seen,
            marker_usage,
            group_marker_usage,
            invalid_requirements,
            missing_min_versions,
        ) = _collect_dependency_state(root)
    except (TypeError, ValueError) as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return PACKAGE_METADATA_ERROR_EXIT_CODE
    conflicts = {key: specs for key, specs in seen.items() if len(specs) > 1}
    marker_mismatches = _find_marker_mismatches(marker_usage)
    group_marker_mismatches = _find_group_marker_mismatches(group_marker_usage)

    failed = (
        conflicts
        or marker_mismatches
        or group_marker_mismatches
        or invalid_requirements
        or missing_min_versions
    )
    return emit_structured_check_outcome(
        CHECK_TITLE,
        failed=bool(failed),
        sections=(
            _failure_report_sections(
                package_count=package_count,
                conflicts=conflicts,
                marker_mismatches=marker_mismatches,
                group_marker_mismatches=group_marker_mismatches,
                invalid_requirements=invalid_requirements,
                missing_min_versions=missing_min_versions,
            )
            if failed
            else ()
        ),
        report_type='dependency_consistency',
    )


class _RequirementState:
    def __init__(self, *, internal: set[str]) -> None:
        """Initialize state with internal package names."""
        self.internal = internal
        self.seen: dict[tuple[str, str | None], dict[str, list[Entry]]] = {}
        self.marker_usage: dict[str, dict[str, MarkerSet]] = {}
        self.group_marker_usage: GroupMarkerUsage = {}
        self.invalid_requirements: list[str] = []
        self.missing_min_versions: list[str] = []


def _iter_requirements(package: PackageRecord) -> Iterable[tuple[str, str]]:
    for dependency in extract_package_dependencies(package):
        yield dependency, 'dependencies'
    for extra_name, dependencies in extract_package_optional_dependencies(package).items():
        for dependency in dependencies:
            yield dependency, f'extra:{extra_name}'


def _parse_requirement(requirement: str) -> tuple[str | None, str | None, str]:
    base, sep, marker = requirement.partition(';')
    base = base.strip()
    marker = ' '.join(marker.split()) if sep else None
    name = parse_requirement_name(requirement)
    if not name:
        return None, marker, base

    lower = base.lower()
    rest = base
    if lower.startswith(name):
        rest = base[len(name) :]
        if rest.startswith('['):
            end = rest.find(']')
            if end != -1:
                rest = rest[end + 1 :]
    spec = rest.strip()
    return name, marker, spec


def _is_self_extra(requirement: str, project_name: str) -> bool:
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _process_requirement(
    requirement: str,
    *,
    package_name: str,
    group: str,
    state: _RequirementState,
) -> None:
    if _is_self_extra(requirement, package_name):
        return
    req_name = parse_requirement_name(requirement)
    if req_name and req_name.lower() in state.internal:
        return
    try:
        parsed = parse_dependency_requirement(requirement)
    except ValueError:
        state.invalid_requirements.append(f'{package_name}: {requirement}')
    else:
        if not has_minimum_version(parsed):
            state.missing_min_versions.append(f'{package_name}: {requirement}')
    name, marker, spec = _parse_requirement(requirement)
    if not name:
        return
    state.marker_usage.setdefault(name, {}).setdefault(package_name, set()).add(marker)
    state.group_marker_usage.setdefault(name, {}).setdefault(package_name, {}).setdefault(
        group, set()
    ).add(marker)
    key = (name, marker)
    state.seen.setdefault(key, {}).setdefault(spec, []).append((package_name, requirement))


def _collect_dependency_state(
    root: Path,
) -> tuple[
    int,
    dict[tuple[str, str | None], dict[str, list[Entry]]],
    dict[str, dict[str, MarkerSet]],
    GroupMarkerUsage,
    list[str],
    list[str],
]:
    package_records = collect_package_records_or_raise(root=root)
    state = _RequirementState(internal=collect_internal_package_names(package_records))
    package_count = 0
    for package in package_records:
        package_count += 1
        for requirement, group in _iter_requirements(package):
            _process_requirement(
                requirement,
                package_name=package.name,
                group=group,
                state=state,
            )
    return (
        package_count,
        state.seen,
        state.marker_usage,
        state.group_marker_usage,
        state.invalid_requirements,
        state.missing_min_versions,
    )


def _render_conflict_bullets(
    conflicts: dict[tuple[str, str | None], dict[str, list[Entry]]],
) -> list[str]:
    bullets = []
    for (name, marker), specs in sorted(conflicts.items()):
        lines = [f'{name} ({marker if marker else "no marker"})']
        for spec, entries in sorted(specs.items()):
            spec_label = spec or '<none>'
            lines.append(f'  spec {spec_label}:')
            for package_name, requirement in sorted(entries):
                lines.append(f'    - {package_name}: {requirement}')
        bullets.append('\n'.join(lines))
    return bullets


def _find_marker_mismatches(
    marker_usage: dict[str, dict[str, MarkerSet]],
) -> dict[str, dict[str, MarkerSet]]:
    mismatches: dict[str, dict[str, MarkerSet]] = {}
    for name, usage in marker_usage.items():
        if len(usage) <= 1:
            continue
        marker_sets = {frozenset(markers) for markers in usage.values()}
        if len(marker_sets) > 1:
            mismatches[name] = usage
    return mismatches


def _render_marker_mismatch_bullets(mismatches: dict[str, dict[str, MarkerSet]]) -> list[str]:
    bullets = []
    for name, usage in sorted(mismatches.items()):
        lines = [name]
        for package_name, markers in sorted(usage.items()):
            marker_labels = sorted(
                marker if marker is not None else '<no marker>' for marker in markers
            )
            label = ', '.join(marker_labels) if marker_labels else '<none>'
            lines.append(f'  - {package_name}: {label}')
        bullets.append('\n'.join(lines))
    return bullets


def _find_group_marker_mismatches(group_usage: GroupMarkerUsage) -> GroupMarkerUsage:
    mismatches: GroupMarkerUsage = {}
    for name, usage in group_usage.items():
        for package_name, groups in usage.items():
            if len(groups) <= 1:
                continue
            group_sets = {frozenset(markers) for markers in groups.values()}
            if len(group_sets) > 1:
                mismatches.setdefault(name, {})[package_name] = groups
    return mismatches


def _render_group_marker_mismatch_bullets(mismatches: GroupMarkerUsage) -> list[str]:
    bullets = []
    for name, packages in sorted(mismatches.items()):
        lines = [name]
        for package_name, groups in sorted(packages.items()):
            lines.append(f'  - {package_name}:')
            for group, markers in sorted(groups.items()):
                marker_labels = sorted(
                    marker if marker is not None else '<no marker>' for marker in markers
                )
                label = ', '.join(marker_labels) if marker_labels else '<none>'
                lines.append(f'      - {group}: {label}')
        bullets.append('\n'.join(lines))
    return bullets


def _failure_report_sections(
    *,
    package_count: int,
    conflicts: dict[tuple[str, str | None], dict[str, list[Entry]]],
    marker_mismatches: dict[str, dict[str, MarkerSet]],
    group_marker_mismatches: GroupMarkerUsage,
    invalid_requirements: list[str],
    missing_min_versions: list[str],
) -> list[dict]:
    issue_total = (
        len(conflicts)
        + len(marker_mismatches)
        + len(group_marker_mismatches)
        + len(invalid_requirements)
        + len(missing_min_versions)
    )
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Packages', package_count),
                ('Issues', issue_total),
                ('Version conflicts', len(conflicts)),
                ('Cross-package marker mismatches', len(marker_mismatches)),
                ('Intra-package marker mismatches', len(group_marker_mismatches)),
                ('Invalid requirements', len(invalid_requirements)),
                ('Missing minimum versions', len(missing_min_versions)),
            ],
        )
    ]
    if conflicts:
        sections.append(
            section_payload(
                'Version conflicts',
                bullets=_render_conflict_bullets(conflicts),
            )
        )
    if marker_mismatches:
        sections.append(
            section_payload(
                'Cross-package marker mismatches',
                bullets=_render_marker_mismatch_bullets(marker_mismatches),
            )
        )
    if group_marker_mismatches:
        sections.append(
            section_payload(
                'Intra-package marker mismatches',
                bullets=_render_group_marker_mismatch_bullets(group_marker_mismatches),
            )
        )
    if invalid_requirements:
        sections.append(
            section_payload(
                'Invalid requirements',
                bullets=sorted(invalid_requirements),
            )
        )
    if missing_min_versions:
        sections.append(
            section_payload(
                'Missing minimum versions',
                bullets=sorted(missing_min_versions),
            )
        )
    sections.append(
        section_payload(
            'Hint',
            bullets=[
                'align external dependency specifiers and marker usage across package '
                'pyproject.toml files'
            ],
        )
    )
    return sections


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
