"""Check package metadata consistency across all package pyprojects."""

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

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


def main() -> int:
    root = repo_root()
    packages = dict(iter_package_pyprojects(root))

    canonical_path = packages.get(CANONICAL_PACKAGE)
    if canonical_path is None:
        print(f'Canonical package {CANONICAL_PACKAGE!r} not found.', file=sys.stderr)
        return 1

    canonical_project = load_pyproject(canonical_path).get('project', {})
    if not isinstance(canonical_project, dict):
        print('Canonical pyproject missing [project] table.', file=sys.stderr)
        return 1

    canonical_version = canonical_project.get('version')
    canonical_requires = canonical_project.get('requires-python')
    canonical_license = normalize_license(canonical_project.get('license'))

    mismatches: List[str] = []
    for name, pyproject in sorted(packages.items()):
        project = load_pyproject(pyproject).get('project', {})
        if not isinstance(project, dict):
            continue
        version = project.get('version')
        requires = project.get('requires-python')
        license_value = normalize_license(project.get('license'))

        if version != canonical_version:
            mismatches.append(f'{name}: version {version!r} != {canonical_version!r}')
        if requires != canonical_requires:
            mismatches.append(f'{name}: requires-python {requires!r} != {canonical_requires!r}')
        if license_value != canonical_license:
            mismatches.append(f'{name}: license {license_value!r} != {canonical_license!r}')

    if mismatches:
        print('Package metadata mismatches detected:')
        for item in mismatches:
            print(f'- {item}')
        return 1

    print('Package metadata consistency check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
