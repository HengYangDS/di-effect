"""Check package metadata consistency across all package pyprojects."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


CANONICAL_PACKAGE = 'di-effect-core'

# ============================================================================
# Helpers
# ============================================================================


def load_pyproject(path: Path) -> Dict[str, object]:
    content = path.read_text(encoding='utf-8-sig')
    return tomllib.loads(content)


def iter_package_pyprojects(root: Path) -> Iterable[Tuple[str, Path]]:
    packages_dir = root / 'packages'
    for pyproject in sorted(packages_dir.glob('*/pyproject.toml')):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str):
            yield name, pyproject


def normalize_license(value: object) -> object:
    return value


def normalize_readme(value: object) -> Optional[Tuple[str, Optional[str], Optional[str]]]:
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


def normalize_authors(value: object) -> Tuple[Tuple[str, str], ...]:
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


def normalize_build_system(value: object) -> Tuple[Tuple[str, ...], Optional[str]]:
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


class CanonicalMetadata(NamedTuple):
    project: Dict[str, object]
    version: object
    requires: object
    license_value: object
    readme_value: Optional[Tuple[str, Optional[str], Optional[str]]]
    authors_value: Tuple[Tuple[str, str], ...]
    build_value: Tuple[Tuple[str, ...], Optional[str]]


def _load_canonical_metadata(packages: Dict[str, Path]) -> CanonicalMetadata:
    canonical_path = packages.get(CANONICAL_PACKAGE)
    if canonical_path is None:
        raise ValueError(f'Canonical package {CANONICAL_PACKAGE!r} not found.')
    canonical_data = load_pyproject(canonical_path)
    canonical_project = canonical_data.get('project', {})
    if not isinstance(canonical_project, dict):
        raise TypeError('Canonical pyproject missing [project] table.')
    return CanonicalMetadata(
        project=canonical_project,
        version=canonical_project.get('version'),
        requires=canonical_project.get('requires-python'),
        license_value=normalize_license(canonical_project.get('license')),
        readme_value=normalize_readme(canonical_project.get('readme')),
        authors_value=normalize_authors(canonical_project.get('authors')),
        build_value=normalize_build_system(canonical_data.get('build-system')),
    )


def _project_mismatches(
    name: str,
    project: Dict[str, object],
    data: Dict[str, object],
    canonical: CanonicalMetadata,
) -> List[str]:
    mismatches: List[str] = []
    version = project.get('version')
    requires = project.get('requires-python')
    license_value = normalize_license(project.get('license'))
    readme_value = normalize_readme(project.get('readme'))
    authors_value = normalize_authors(project.get('authors'))
    build_value = normalize_build_system(data.get('build-system'))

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
    print('Package metadata mismatches detected:')
    for item in mismatches:
        print(f'- {item}')


def main() -> int:
    root = repo_root()
    packages = dict(iter_package_pyprojects(root))

    try:
        canonical = _load_canonical_metadata(packages)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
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

    print('Package metadata consistency check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
