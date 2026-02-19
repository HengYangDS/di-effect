"""Check dependency version consistency across package pyprojects."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import parse_requirement_name
from scripts._shared._script_utils import repo_root
from scripts._shared._toml import tomllib

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


try:
    from packaging.requirements import InvalidRequirement
    from packaging.requirements import Requirement
except ImportError as exc:  # pragma: no cover - optional in minimal envs
    raise SystemExit('packaging is required to validate dependency specifiers') from exc


Entry = Tuple[str, str]
MarkerSet = Set[Optional[str]]
GroupMarkerUsage = Dict[str, Dict[str, Dict[str, MarkerSet]]]
MIN_VERSION_OPERATORS = {'>=', '>', '==', '~=', '==='}


class RequirementState:
    def __init__(self, *, internal: Set[str]) -> None:
        self.internal = internal
        self.seen: Dict[Tuple[str, Optional[str]], Dict[str, List[Entry]]] = {}
        self.marker_usage: Dict[str, Dict[str, MarkerSet]] = {}
        self.group_marker_usage: GroupMarkerUsage = {}
        self.invalid_requirements: List[str] = []
        self.missing_min_versions: List[str] = []


# ============================================================================
# Helpers
# ============================================================================


def load_pyproject(path: Path) -> Dict[str, object]:
    content = path.read_text(encoding='utf-8-sig')
    return tomllib.loads(content)


def iter_package_pyprojects(root: Path) -> Iterable[Path]:
    packages_dir = root / 'packages'
    yield from sorted(packages_dir.glob('*/pyproject.toml'))


def collect_internal_packages(root: Path) -> Set[str]:
    internal: Set[str] = set()
    for pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            internal.add(name.lower())
    return internal


def iter_requirements(project: Dict[str, object]) -> Iterable[Tuple[str, str]]:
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


def parse_requirement(requirement: str) -> Tuple[Optional[str], Optional[str], str]:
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


def is_self_extra(requirement: str, project_name: str) -> bool:
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def has_min_version(requirement: Requirement) -> bool:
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
    state: RequirementState,
) -> None:
    """Return process requirement."""
    if is_self_extra(requirement, package_name):
        return
    req_name = parse_requirement_name(requirement)
    if req_name and req_name.lower() in state.internal:
        return
    try:
        parsed = Requirement(requirement)
    except InvalidRequirement:
        state.invalid_requirements.append(f'{package_name}: {requirement}')
    else:
        if not has_min_version(parsed):
            state.missing_min_versions.append(f'{package_name}: {requirement}')
    name, marker, spec = parse_requirement(requirement)
    if not name:
        return
    state.marker_usage.setdefault(name, {}).setdefault(package_name, set()).add(marker)
    state.group_marker_usage.setdefault(name, {}).setdefault(package_name, {}).setdefault(
        group, set()
    ).add(marker)
    key = (name, marker)
    state.seen.setdefault(key, {}).setdefault(spec, []).append((package_name, requirement))


def collect_dependency_state(
    root: Path,
) -> Tuple[
    Dict[Tuple[str, Optional[str]], Dict[str, List[Entry]]],
    Dict[str, Dict[str, MarkerSet]],
    GroupMarkerUsage,
    List[str],
    List[str],
]:
    state = RequirementState(internal=collect_internal_packages(root))
    for pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        package_name = project.get('name')
        if not isinstance(package_name, str):
            continue
        for requirement, group in iter_requirements(project):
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


def print_conflicts(conflicts: Dict[Tuple[str, Optional[str]], Dict[str, List[Entry]]]) -> None:
    print('Dependency version mismatches detected:')
    for (name, marker), specs in sorted(conflicts.items()):
        marker_label = marker if marker else 'no marker'
        print(f'- {name} ({marker_label})')
        for spec, entries in sorted(specs.items()):
            spec_label = spec or '<none>'
            print(f'  spec {spec_label}:')
            for package_name, requirement in entries:
                print(f'    - {package_name}: {requirement}')
    print('')


def print_issue_list(title: str, entries: List[str]) -> None:
    print(title)
    for entry in sorted(entries):
        print(f'- {entry}')
    print('')


def find_marker_mismatches(
    marker_usage: Dict[str, Dict[str, MarkerSet]],
) -> Dict[str, Dict[str, MarkerSet]]:
    mismatches: Dict[str, Dict[str, MarkerSet]] = {}
    for name, usage in marker_usage.items():
        if len(usage) <= 1:
            continue
        marker_sets = {frozenset(markers) for markers in usage.values()}
        if len(marker_sets) > 1:
            mismatches[name] = usage
    return mismatches


def print_marker_mismatches(mismatches: Dict[str, Dict[str, MarkerSet]]) -> None:
    print('Dependency marker variants must be consistent across packages:')
    for name, usage in sorted(mismatches.items()):
        print(f'- {name}:')
        for package_name, markers in sorted(usage.items()):
            marker_labels = sorted(
                marker if marker is not None else '<no marker>' for marker in markers
            )
            label = ', '.join(marker_labels) if marker_labels else '<none>'
            print(f'  - {package_name}: {label}')
    print('')


def find_group_marker_mismatches(group_usage: GroupMarkerUsage) -> GroupMarkerUsage:
    mismatches: GroupMarkerUsage = {}
    for name, usage in group_usage.items():
        for package_name, groups in usage.items():
            if len(groups) <= 1:
                continue
            group_sets = {frozenset(markers) for markers in groups.values()}
            if len(group_sets) > 1:
                mismatches.setdefault(name, {})[package_name] = groups
    return mismatches


def print_group_marker_mismatches(mismatches: GroupMarkerUsage) -> None:
    print('Dependency marker variants must match within each package:')
    for name, packages in sorted(mismatches.items()):
        print(f'- {name}:')
        for package_name, groups in sorted(packages.items()):
            print(f'  - {package_name}:')
            for group, markers in sorted(groups.items()):
                marker_labels = sorted(
                    marker if marker is not None else '<no marker>' for marker in markers
                )
                label = ', '.join(marker_labels) if marker_labels else '<none>'
                print(f'    - {group}: {label}')
    print('')


def main() -> int:
    root = repo_root()
    seen, marker_usage, group_marker_usage, invalid_requirements, missing_min_versions = (
        collect_dependency_state(root)
    )
    conflicts = {key: specs for key, specs in seen.items() if len(specs) > 1}
    marker_mismatches = find_marker_mismatches(marker_usage)
    group_marker_mismatches = find_group_marker_mismatches(group_marker_usage)
    if conflicts:
        print_conflicts(conflicts)

    if marker_mismatches:
        print_marker_mismatches(marker_mismatches)

    if group_marker_mismatches:
        print_group_marker_mismatches(group_marker_mismatches)

    if invalid_requirements:
        print_issue_list('Invalid dependency entries detected:', invalid_requirements)

    if missing_min_versions:
        print_issue_list('Dependencies missing minimum versions:', missing_min_versions)

    if (
        conflicts
        or marker_mismatches
        or group_marker_mismatches
        or invalid_requirements
        or missing_min_versions
    ):
        return 1

    print('Dependency consistency check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
