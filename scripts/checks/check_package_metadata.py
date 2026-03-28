"""Check package metadata consistency across all package pyprojects."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.package_metadata_policy import PACKAGE_METADATA_CANONICAL_PACKAGE
from di_effect_tooling.repo.packages import iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


CANONICAL_PACKAGE = PACKAGE_METADATA_CANONICAL_PACKAGE

# ============================================================================
# Helpers
# ============================================================================


def _iter_package_pyprojects_with_names(root: Path) -> Iterable[Tuple[str, Path]]:
    """Yield package names and pyproject paths for repo packages."""
    for pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str):
            yield name, pyproject


def _normalize_license(value: object) -> object:
    """Normalize license metadata for comparison."""
    return value


def _normalize_readme(value: object) -> Optional[Tuple[str, Optional[str], Optional[str]]]:
    """Normalize readme metadata for comparison."""
    if value is None:
        return None
    if isinstance(value, str):
        return ('file', value, None)
    if isinstance(value, dict):
        file_value = value.get('file')
        text_value = value.get('text')
        content_type = value.get('content-type')
        if file_value and not text_value:
            return ('file', file_value, content_type)
        return ('text', text_value, content_type)
    return ('other', str(value), None)


def _normalize_authors(value: object) -> Tuple[Tuple[str, str], ...]:
    """Normalize authors metadata for comparison."""
    if not value:
        return ()
    if not isinstance(value, list):
        return ((str(value), ''),)
    entries: List[Tuple[str, str]] = []
    for entry in value:
        if isinstance(entry, dict):
            name = entry.get('name') or ''
            email = entry.get('email') or ''
            entries.append((str(name), str(email)))
        else:
            entries.append((str(entry), ''))
    return tuple(sorted(entries))


def _normalize_build_system(value: object) -> Tuple[Tuple[str, ...], Optional[str]]:
    """Normalize build-system metadata for comparison."""
    if not isinstance(value, dict):
        return (), None
    requires = value.get('requires')
    backend = value.get('build-backend')
    requires_list: List[str] = []
    if isinstance(requires, list):
        requires_list = [str(item) for item in requires]
    elif requires is not None:
        requires_list = [str(requires)]
    return tuple(requires_list), str(backend) if backend is not None else None


class _CanonicalMetadata(NamedTuple):
    """Canonical metadata."""

    project: Dict[str, object]
    version: object
    requires: object
    license_value: object
    readme_value: Optional[Tuple[str, Optional[str], Optional[str]]]
    authors_value: Tuple[Tuple[str, str], ...]
    build_value: Tuple[Tuple[str, ...], Optional[str]]


def _load_canonical_metadata(packages: Dict[str, Path]) -> _CanonicalMetadata:
    """Load canonical metadata."""
    canonical_path = packages.get(CANONICAL_PACKAGE)
    if canonical_path is None:
        raise ValueError(f'Canonical package {CANONICAL_PACKAGE!r} not found.')
    canonical_data = load_pyproject(canonical_path)
    canonical_project = canonical_data.get('project', {})
    if not isinstance(canonical_project, dict):
        raise TypeError('Canonical pyproject missing [project] table.')
    return _CanonicalMetadata(
        project=canonical_project,
        version=canonical_project.get('version'),
        requires=canonical_project.get('requires-python'),
        license_value=_normalize_license(canonical_project.get('license')),
        readme_value=_normalize_readme(canonical_project.get('readme')),
        authors_value=_normalize_authors(canonical_project.get('authors')),
        build_value=_normalize_build_system(canonical_data.get('build-system')),
    )


def _project_mismatches(
    name: str,
    project: Dict[str, object],
    data: Dict[str, object],
    canonical: _CanonicalMetadata,
) -> List[str]:
    """Return project mismatches."""
    mismatches: List[str] = []
    version = project.get('version')
    requires = project.get('requires-python')
    license_value = _normalize_license(project.get('license'))
    readme_value = _normalize_readme(project.get('readme'))
    authors_value = _normalize_authors(project.get('authors'))
    build_value = _normalize_build_system(data.get('build-system'))

    if version != canonical.version:
        mismatches.append(f'{name}: version {version!r} != {canonical.version!r}')
    if requires != canonical.requires:
        mismatches.append(f'{name}: requires-python {requires!r} != {canonical.requires!r}')
    if license_value != canonical.license_value:
        mismatches.append(f'{name}: license {license_value!r} != {canonical.license_value!r}')
    if readme_value != canonical.readme_value:
        mismatches.append(
            f'{name}: readme {project.get("readme")!r} != {canonical.project.get("readme")!r}'
        )
    if authors_value != canonical.authors_value:
        mismatches.append(
            f'{name}: authors {project.get("authors")!r} != {canonical.project.get("authors")!r}'
        )
    if build_value != canonical.build_value:
        mismatches.append(f'{name}: build-system {build_value!r} != {canonical.build_value!r}')
    return mismatches


def _print_mismatches(mismatches: List[str]) -> None:
    """Return print mismatches."""
    emit_check_failure_report('Package metadata consistency', issues=mismatches)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the package metadata consistency check."""
    root = repo_root()
    packages = dict(_iter_package_pyprojects_with_names(root))

    try:
        canonical = _load_canonical_metadata(packages)
    except (TypeError, ValueError) as exc:
        emit_check_failure_report(
            'Package metadata consistency',
            issues=[str(exc)],
        )
        return 1

    mismatches: List[str] = []
    for name, pyproject in sorted(packages.items()):
        data = load_pyproject(pyproject)
        project = data.get('project', {})
        if not isinstance(project, dict):
            continue
        mismatches.extend(_project_mismatches(name, project, data, canonical))

    if mismatches:
        _print_mismatches(mismatches)
        return 1

    emit_check_success('Package metadata consistency')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
