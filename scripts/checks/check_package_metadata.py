"""Check package metadata consistency across all package pyprojects."""

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import repo_root  # noqa: E402

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


CANONICAL_PACKAGE = 'di-effect-core'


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
        return tuple()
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
        return tuple(), None
    requires = value.get('requires')
    backend = value.get('build-backend')
    requires_list: List[str] = []
    if isinstance(requires, list):
        requires_list = [str(item) for item in requires]
    elif requires is not None:
        requires_list = [str(requires)]
    return tuple(requires_list), str(backend) if backend is not None else None


def main() -> int:
    root = repo_root()
    packages = dict(iter_package_pyprojects(root))

    canonical_path = packages.get(CANONICAL_PACKAGE)
    if canonical_path is None:
        print(f'Canonical package {CANONICAL_PACKAGE!r} not found.', file=sys.stderr)
        return 1

    canonical_data = load_pyproject(canonical_path)
    canonical_project = canonical_data.get('project', {})
    if not isinstance(canonical_project, dict):
        print('Canonical pyproject missing [project] table.', file=sys.stderr)
        return 1

    canonical_version = canonical_project.get('version')
    canonical_requires = canonical_project.get('requires-python')
    canonical_license = normalize_license(canonical_project.get('license'))
    canonical_readme = normalize_readme(canonical_project.get('readme'))
    canonical_authors = normalize_authors(canonical_project.get('authors'))
    canonical_build = normalize_build_system(canonical_data.get('build-system'))

    mismatches: List[str] = []
    for name, pyproject in sorted(packages.items()):
        data = load_pyproject(pyproject)
        project = data.get('project', {})
        if not isinstance(project, dict):
            continue
        version = project.get('version')
        requires = project.get('requires-python')
        license_value = normalize_license(project.get('license'))
        readme_value = normalize_readme(project.get('readme'))
        authors_value = normalize_authors(project.get('authors'))
        build_value = normalize_build_system(data.get('build-system'))

        if version != canonical_version:
            mismatches.append(f'{name}: version {version!r} != {canonical_version!r}')
        if requires != canonical_requires:
            mismatches.append(f'{name}: requires-python {requires!r} != {canonical_requires!r}')
        if license_value != canonical_license:
            mismatches.append(f'{name}: license {license_value!r} != {canonical_license!r}')
        if readme_value != canonical_readme:
            mismatches.append(f'{name}: readme {project.get("readme")!r} != {canonical_project.get("readme")!r}')
        if authors_value != canonical_authors:
            mismatches.append(f'{name}: authors {project.get("authors")!r} != {canonical_project.get("authors")!r}')
        if build_value != canonical_build:
            mismatches.append(f'{name}: build-system {build_value!r} != {canonical_build!r}')

    if mismatches:
        print('Package metadata mismatches detected:')
        for item in mismatches:
            print(f'- {item}')
        return 1

    print('Package metadata consistency check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
