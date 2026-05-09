"""Package inventory loading helpers.

Responsibility: load tracked package metadata records from package pyproject.toml files.
Usage: import from repo-owned library code; scripts should go through `di_effect_tooling.cli.metadata.package`.
Boundary: reads package pyproject.toml files only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.paths.packages import iter_package_pyprojects
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

PackageDataLoader = Callable[[Path], Dict[str, object]]

# ============================================================================
# Public API
# ============================================================================


def iter_package_records(
    root: Optional[Path] = None,
    *,
    data_loader: Optional[PackageDataLoader] = None,
) -> Iterable[PackageRecord]:
    """Iterate tracked package metadata records."""
    base = root or repo_root()
    loader = data_loader or load_pyproject
    for pyproject_path in iter_package_pyprojects(base):
        data = loader(pyproject_path)
        project = mapping_or_empty(data.get('project'))
        if not project:
            continue
        name = project.get('name')
        if not isinstance(name, str) or not name:
            continue
        yield PackageRecord(
            name=name,
            directory=pyproject_path.parent,
            pyproject_path=pyproject_path,
            project=project,
            data=data,
        )


def collect_package_records(
    root: Optional[Path] = None,
    *,
    data_loader: Optional[PackageDataLoader] = None,
) -> List[PackageRecord]:
    """Return tracked package metadata records as a list."""
    return list(iter_package_records(root, data_loader=data_loader))


def collect_package_records_strict(root: Optional[Path] = None) -> List[PackageRecord]:
    """Return package records with strict repo-relative pyproject error reporting."""
    base = root or repo_root()
    return [
        _build_package_record_strict(pyproject_path, base)
        for pyproject_path in iter_package_pyprojects(base)
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def _format_pyproject_error(pyproject_path: Path, root: Path, exc: ValueError) -> str:
    message = str(exc).strip()
    prefix = 'pyproject.toml: '
    if message.startswith(prefix):
        message = message[len(prefix) :]
    return _format_pyproject_message(pyproject_path, root, message)


def _format_pyproject_message(pyproject_path: Path, root: Path, message: str) -> str:
    try:
        path_label = pyproject_path.relative_to(root).as_posix()
    except ValueError:
        path_label = pyproject_path.as_posix()
    return f'{path_label}: {message}'


def _load_package_pyproject_or_raise(pyproject_path: Path, root: Path) -> Dict[str, object]:
    try:
        return load_pyproject(pyproject_path)
    except ValueError as exc:
        raise ValueError(_format_pyproject_error(pyproject_path, root, exc)) from exc


def _build_package_record_strict(pyproject_path: Path, root: Path) -> PackageRecord:
    data = _load_package_pyproject_or_raise(pyproject_path, root)
    raw_project = data.get('project')
    if raw_project is None:
        message = 'missing [project] table'
        raise ValueError(_format_pyproject_message(pyproject_path, root, message))
    if not isinstance(raw_project, MappingABC):
        message = 'invalid [project] table'
        raise TypeError(_format_pyproject_message(pyproject_path, root, message))
    project = mapping_or_empty(raw_project)
    name = project.get('name')
    if name is None:
        message = 'missing project.name'
        raise ValueError(_format_pyproject_message(pyproject_path, root, message))
    if not isinstance(name, str):
        message = 'invalid project.name'
        raise TypeError(_format_pyproject_message(pyproject_path, root, message))
    if not name.strip():
        message = 'invalid project.name'
        raise ValueError(_format_pyproject_message(pyproject_path, root, message))
    return PackageRecord(
        name=name,
        directory=pyproject_path.parent,
        pyproject_path=pyproject_path,
        project=project,
        data=data,
    )
