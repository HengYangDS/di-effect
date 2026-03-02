"""Check dependency version consistency across package pyprojects."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import iter_package_pyprojects as _iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


try:
    from packaging.requirements import InvalidRequirement
    from packaging.requirements import Requirement
except ImportError as exc:  # pragma: no cover - optional in minimal envs
    raise SystemExit('packaging is required to validate dependency specifiers') from exc


Entry = Tuple[str, str]
MarkerSet = Set[Optional[str]]
GroupMarkerUsage = Dict[str, Dict[str, Dict[str, MarkerSet]]]
MIN_VERSION_OPERATORS = {'>=', '>', '==', '~=', '==='}

# ============================================================================
# Helpers
# ============================================================================


class _RequirementState:
    """Track dependency specs and validation issues."""

    def __init__(self, *, internal: Set[str]) -> None:
        """Initialize state with internal package names."""
        self.internal = internal
        self.seen: Dict[Tuple[str, Optional[str]], Dict[str, List[Entry]]] = {}
        self.marker_usage: Dict[str, Dict[str, MarkerSet]] = {}
        self.group_marker_usage: GroupMarkerUsage = {}
        self.invalid_requirements: List[str] = []
        self.missing_min_versions: List[str] = []


def _collect_internal_packages(root: Path) -> Set[str]:
    """Collect internal package names from pyprojects."""
    internal: Set[str] = set()
    for pyproject in _iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            internal.add(name.lower())
    return internal


def _iter_requirements(project: Dict[str, object]) -> Iterable[Tuple[str, str]]:
    """Yield (requirement, group) entries from a project."""
    dependencies = project.get('dependencies') or []
    if isinstance(dependencies, list):
        for dep in dependencies:
            if isinstance(dep, str):
                yield dep, 'dependencies'
    optional = project.get('optional-dependencies') or {}
    if isinstance(optional, dict):
        for extra_name, deps in optional.items():
            if not deps:
                continue
            if not isinstance(deps, list):
                continue
            for dep in deps:
                if isinstance(dep, str):
                    yield dep, f'extra:{extra_name}'


def _parse_requirement(requirement: str) -> Tuple[Optional[str], Optional[str], str]:
    """Parse a requirement into name, marker, and specifier string."""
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
    """Return True when the requirement references its own extra."""
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _has_min_version(requirement: Requirement) -> bool:
    """Return True when a requirement has a minimum version."""
    if requirement.url:
        return True
    if not requirement.specifier:
        return False
    return any(spec.operator in MIN_VERSION_OPERATORS for spec in requirement.specifier)


def _process_requirement(
    requirement: str,
    *,
    package_name: str,
    group: str,
    state: _RequirementState,
) -> None:
    """Process a requirement and update shared state."""
    if _is_self_extra(requirement, package_name):
        return
    req_name = parse_requirement_name(requirement)
    if req_name and req_name.lower() in state.internal:
        return
    try:
        parsed = Requirement(requirement)
    except InvalidRequirement:
        state.invalid_requirements.append(f'{package_name}: {requirement}')
    else:
        if not _has_min_version(parsed):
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
) -> Tuple[
    Dict[Tuple[str, Optional[str]], Dict[str, List[Entry]]],
    Dict[str, Dict[str, MarkerSet]],
    GroupMarkerUsage,
    List[str],
    List[str],
]:
    """Collect dependency state across package pyprojects."""
    state = _RequirementState(internal=_collect_internal_packages(root))
    for pyproject in _iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        package_name = project.get('name')
        if not isinstance(package_name, str):
            continue
        for requirement, group in _iter_requirements(project):
            _process_requirement(
                requirement,
                package_name=package_name,
                group=group,
                state=state,
            )
    return (
        state.seen,
        state.marker_usage,
        state.group_marker_usage,
        state.invalid_requirements,
        state.missing_min_versions,
    )


def _print_conflicts(conflicts: Dict[Tuple[str, Optional[str]], Dict[str, List[Entry]]]) -> None:
    """Emit dependency spec conflicts."""
    emit_line('Dependency version mismatches detected:')
    for (name, marker), specs in sorted(conflicts.items()):
        marker_label = marker if marker else 'no marker'
        emit_line(f'- {name} ({marker_label})')
        for spec, entries in sorted(specs.items()):
            spec_label = spec or '<none>'
            emit_line(f'  spec {spec_label}:')
            for package_name, requirement in entries:
                emit_line(f'    - {package_name}: {requirement}')
    emit_line('')


def _print_issue_list(title: str, entries: List[str]) -> None:
    """Emit a titled list of issues."""
    emit_line(title)
    for entry in sorted(entries):
        emit_line(f'- {entry}')
    emit_line('')


def _find_marker_mismatches(
    marker_usage: Dict[str, Dict[str, MarkerSet]],
) -> Dict[str, Dict[str, MarkerSet]]:
    """Find marker mismatches across packages."""
    mismatches: Dict[str, Dict[str, MarkerSet]] = {}
    for name, usage in marker_usage.items():
        if len(usage) <= 1:
            continue
        marker_sets = {frozenset(markers) for markers in usage.values()}
        if len(marker_sets) > 1:
            mismatches[name] = usage
    return mismatches


def _print_marker_mismatches(mismatches: Dict[str, Dict[str, MarkerSet]]) -> None:
    """Emit marker mismatch details."""
    emit_line('Dependency marker variants must be consistent across packages:')
    for name, usage in sorted(mismatches.items()):
        emit_line(f'- {name}:')
        for package_name, markers in sorted(usage.items()):
            marker_labels = sorted(
                marker if marker is not None else '<no marker>' for marker in markers
            )
            label = ', '.join(marker_labels) if marker_labels else '<none>'
            emit_line(f'  - {package_name}: {label}')
    emit_line('')


def _find_group_marker_mismatches(group_usage: GroupMarkerUsage) -> GroupMarkerUsage:
    """Find marker mismatches within groups per package."""
    mismatches: GroupMarkerUsage = {}
    for name, usage in group_usage.items():
        for package_name, groups in usage.items():
            if len(groups) <= 1:
                continue
            group_sets = {frozenset(markers) for markers in groups.values()}
            if len(group_sets) > 1:
                mismatches.setdefault(name, {})[package_name] = groups
    return mismatches


def _print_group_marker_mismatches(mismatches: GroupMarkerUsage) -> None:
    """Emit group marker mismatch details."""
    emit_line('Dependency marker variants must match within each package:')
    for name, packages in sorted(mismatches.items()):
        emit_line(f'- {name}:')
        for package_name, groups in sorted(packages.items()):
            emit_line(f'  - {package_name}:')
            for group, markers in sorted(groups.items()):
                marker_labels = sorted(
                    marker if marker is not None else '<no marker>' for marker in markers
                )
                label = ', '.join(marker_labels) if marker_labels else '<none>'
                emit_line(f'    - {group}: {label}')
    emit_line('')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    seen, marker_usage, group_marker_usage, invalid_requirements, missing_min_versions = (
        _collect_dependency_state(root)
    )
    conflicts = {key: specs for key, specs in seen.items() if len(specs) > 1}
    marker_mismatches = _find_marker_mismatches(marker_usage)
    group_marker_mismatches = _find_group_marker_mismatches(group_marker_usage)
    if conflicts:
        _print_conflicts(conflicts)

    if marker_mismatches:
        _print_marker_mismatches(marker_mismatches)

    if group_marker_mismatches:
        _print_group_marker_mismatches(group_marker_mismatches)

    if invalid_requirements:
        _print_issue_list('Invalid dependency entries detected:', invalid_requirements)

    if missing_min_versions:
        _print_issue_list('Dependencies missing minimum versions:', missing_min_versions)

    if (
        conflicts
        or marker_mismatches
        or group_marker_mismatches
        or invalid_requirements
        or missing_min_versions
    ):
        return 1

    emit_line('Dependency consistency check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
