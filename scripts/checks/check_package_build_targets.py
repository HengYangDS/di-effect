"""Check Hatch build targets in package pyproject.toml files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._pyproject_io import load_pyproject
from scripts._shared._script_utils import iter_package_pyprojects
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


EXPECTED_SOURCES = ['src']

# ============================================================================
# Helpers
# ============================================================================


def _iter_package_pyprojects_with_names(root: Path) -> Iterable[Tuple[str, Path]]:
    for pyproject in iter_package_pyprojects(root):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            yield name, pyproject


def _as_list(value: object) -> Optional[List[str]]:
    """Return as list."""
    if value is None:
        return None
    if not isinstance(value, list):
        return None
    if not all(isinstance(item, str) for item in value):
        return None
    return value


def _expected_include(module: str) -> List[str]:
    return [f'/src/{module}']


def _validate_targets(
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
    expected = _expected_include(module)

    if include is None:
        errors.append(f'{rel_path}: wheel.include must be a list of strings')
    elif include != expected:
        errors.append(f'{rel_path}: wheel.include {include!r} != {expected!r}')

    if sources is None:
        errors.append(f'{rel_path}: wheel.sources must be a list of strings')
    elif sources != EXPECTED_SOURCES:
        errors.append(f'{rel_path}: wheel.sources {sources!r} != {EXPECTED_SOURCES!r}')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    errors: List[str] = []

    for name, pyproject in _iter_package_pyprojects_with_names(root):
        data = load_pyproject(pyproject)
        rel_path = pyproject.relative_to(root).as_posix()
        _validate_targets(data, project_name=name, rel_path=rel_path, errors=errors)

    if errors:
        emit_line('Package build target mismatches detected:')
        for error in errors:
            emit_line(f'- {error}')
        return 1

    emit_line('Package build target check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
