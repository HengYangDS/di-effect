"""Check Hatch build targets in package pyproject.toml files."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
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


EXPECTED_SOURCES = ['src']

# ============================================================================
# Helpers
# ============================================================================


def load_pyproject(path: Path) -> Dict[str, object]:
    return tomllib.loads(path.read_text(encoding='utf-8-sig'))


def iter_package_pyprojects(root: Path) -> Iterable[Tuple[str, Path]]:
    packages_dir = root / 'packages'
    for pyproject in sorted(packages_dir.glob('*/pyproject.toml')):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            yield name, pyproject


def _as_list(value: object) -> Optional[List[str]]:
    if value is None:
        return None
    if not isinstance(value, list):
        return None
    if not all(isinstance(item, str) for item in value):
        return None
    return value


def expected_include(module: str) -> List[str]:
    return [f'/src/{module}']


def validate_targets(
    data: Dict[str, object], *, project_name: str, rel_path: str, errors: List[str]
) -> None:
    module = project_name.replace('-', '_')
    tool = data.get('tool', {})
    if not isinstance(tool, dict):
        errors.append(f'{rel_path}: missing [tool] table')
        return
    hatch = tool.get('hatch', {})
    if not isinstance(hatch, dict):
        errors.append(f'{rel_path}: missing [tool.hatch] table')
        return
    build = hatch.get('build', {})
    if not isinstance(build, dict):
        errors.append(f'{rel_path}: missing [tool.hatch.build] table')
        return
    targets = build.get('targets', {})
    if not isinstance(targets, dict):
        errors.append(f'{rel_path}: missing [tool.hatch.build.targets] table')
        return
    wheel = targets.get('wheel')
    if not isinstance(wheel, dict):
        errors.append(f'{rel_path}: missing [tool.hatch.build.targets.wheel] table')
        return

    include = _as_list(wheel.get('include'))
    sources = _as_list(wheel.get('sources'))
    expected = expected_include(module)

    if include is None:
        errors.append(f'{rel_path}: wheel.include must be a list of strings')
    elif include != expected:
        errors.append(f'{rel_path}: wheel.include {include!r} != {expected!r}')

    if sources is None:
        errors.append(f'{rel_path}: wheel.sources must be a list of strings')
    elif sources != EXPECTED_SOURCES:
        errors.append(f'{rel_path}: wheel.sources {sources!r} != {EXPECTED_SOURCES!r}')


def main() -> int:
    root = repo_root()
    errors: List[str] = []

    for name, pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        rel_path = pyproject.relative_to(root).as_posix()
        validate_targets(data, project_name=name, rel_path=rel_path, errors=errors)

    if errors:
        print('Package build target mismatches detected:')
        for error in errors:
            print(f'- {error}')
        return 1

    print('Package build target check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
