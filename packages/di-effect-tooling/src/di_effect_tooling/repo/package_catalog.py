"""Package catalog helpers for repo-owned package metadata workflows.

Responsibility: Load tracked package metadata records from package pyproject.toml files.
Usage: Import from repo-owned library code; scripts should go through di_effect_tooling.cli.package_metadata_runtime.
Boundary: Reads package pyproject.toml files only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_compat.attrs import frozen
from di_effect_tooling.packaging.project_dependencies import extract_project_dependencies
from di_effect_tooling.packaging.project_dependencies import extract_project_optional_dependencies
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.packages import iter_package_pyprojects
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PackageRecord',
    'collect_internal_package_names',
    'collect_package_records',
    'collect_package_records_strict',
    'extract_package_dependencies',
    'extract_package_optional_dependencies',
    'iter_package_records',
    'resolve_package_records',
]

# ============================================================================
# Types
# ============================================================================


PackageDataLoader = Callable[[Path], Dict[str, object]]


@frozen
class PackageRecord:
    """Tracked package metadata record."""

    name: str
    directory: Path
    pyproject_path: Path
    project: Dict[str, object]
    data: Dict[str, object]

    @property
    def module_name(self) -> str:
        """Return the importable module name for the package."""
        return self.name.replace('-', '_')

    @property
    def directory_name(self) -> str:
        """Return the package directory name."""
        return self.directory.name

    @property
    def src_path(self) -> Path:
        """Return the package src/ directory path."""
        return self.directory / 'src'

    @property
    def module_path(self) -> Path:
        """Return the package module root path."""
        return self.src_path / self.module_name


def _format_pyproject_error(pyproject_path: Path, root: Path, exc: ValueError) -> str:
    """Return one stable repo-relative pyproject error message."""
    message = str(exc).strip()
    prefix = 'pyproject.toml: '
    if message.startswith(prefix):
        message = message[len(prefix) :]
    return _format_pyproject_message(pyproject_path, root, message)


def _format_pyproject_message(pyproject_path: Path, root: Path, message: str) -> str:
    """Return one stable repo-relative pyproject message."""
    try:
        path_label = pyproject_path.relative_to(root).as_posix()
    except ValueError:
        path_label = pyproject_path.as_posix()
    return '{0}: {1}'.format(path_label, message)


def _load_package_pyproject_or_raise(pyproject_path: Path, root: Path) -> Dict[str, object]:
    """Load one package pyproject with stable repo-relative failure messages."""
    try:
        return load_pyproject(pyproject_path)
    except ValueError as exc:
        raise ValueError(_format_pyproject_error(pyproject_path, root, exc)) from exc


def _build_package_record_strict(pyproject_path: Path, root: Path) -> PackageRecord:
    """Load and validate one package record from a tracked package pyproject."""
    data = _load_package_pyproject_or_raise(pyproject_path, root)
    project = data.get('project')
    if project is None:
        message = 'missing [project] table'
        raise ValueError(_format_pyproject_message(pyproject_path, root, message))
    if not isinstance(project, dict):
        message = 'invalid [project] table'
        raise TypeError(_format_pyproject_message(pyproject_path, root, message))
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


# ============================================================================
# Public API
# ============================================================================


def iter_package_records(
    root: Optional[Path] = None,
    *,
    data_loader: Optional[PackageDataLoader] = None,
) -> Iterable[PackageRecord]:
    """Iterate tracked package metadata records.

    Args:
        root (Optional[Path]): Repository root override.
        data_loader (Optional[PackageDataLoader]): Custom pyproject loader override.

    Yields:
        PackageRecord: One record per tracked package pyproject.
    """
    base = root or repo_root()
    loader = data_loader or load_pyproject
    for pyproject_path in iter_package_pyprojects(base):
        data = loader(pyproject_path)
        project = data.get('project')
        if not isinstance(project, dict):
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
    """Return tracked package metadata records as a list.

    Library-only surface: scripts should use
    di_effect_tooling.cli.package_metadata_runtime instead.

    Args:
        root (Optional[Path]): Repository root override.
        data_loader (Optional[PackageDataLoader]): Custom pyproject loader override.

    Returns:
        List[PackageRecord]: Package records in package-directory order.
    """
    return list(iter_package_records(root, data_loader=data_loader))


def collect_package_records_strict(root: Optional[Path] = None) -> List[PackageRecord]:
    """Return package records with strict repo-relative pyproject error reporting.

    Library-only surface: scripts should use
    di_effect_tooling.cli.package_metadata_runtime instead.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        List[PackageRecord]: Package records in package-directory order.

    Raises:
        TypeError: When any package project metadata uses invalid types.
        ValueError: When any package pyproject cannot be loaded or required metadata is missing.
    """
    base = root or repo_root()
    return [
        _build_package_record_strict(pyproject_path, base)
        for pyproject_path in iter_package_pyprojects(base)
    ]


def collect_internal_package_names(packages: Sequence[PackageRecord]) -> Set[str]:
    """Return normalized internal package names from package records.

    Args:
        packages (Sequence[PackageRecord]): Tracked package records.

    Returns:
        Set[str]: Lower-cased internal package names.
    """
    return {package.name.lower() for package in packages if package.name.strip()}


def extract_package_dependencies(package: PackageRecord) -> List[str]:
    """Return validated project.dependencies entries for one package.

    Args:
        package (PackageRecord): Tracked package metadata record.

    Returns:
        List[str]: Dependency requirements in source order.

    Raises:
        TypeError: When the dependency field is not a list of strings.
    """
    return extract_project_dependencies(
        package.project,
        source_label=str(package.pyproject_path),
    )


def extract_package_optional_dependencies(package: PackageRecord) -> Dict[str, List[str]]:
    """Return validated project.optional-dependencies entries for one package.

    Args:
        package (PackageRecord): Tracked package metadata record.

    Returns:
        Dict[str, List[str]]: Optional dependency groups mapped to requirements.

    Raises:
        TypeError: When optional-dependencies is not a mapping of string lists.
    """
    return extract_project_optional_dependencies(
        package.project,
        source_label=str(package.pyproject_path),
    )


def resolve_package_records(
    packages: Sequence[PackageRecord],
    selections: Sequence[str],
) -> List[PackageRecord]:
    """Resolve user selections against package names or directory names.

    Library-only surface: scripts should use
    di_effect_tooling.cli.package_metadata_runtime instead.

    Args:
        packages (Sequence[PackageRecord]): Available package records.
        selections (Sequence[str]): Requested package names or directory names.

    Returns:
        List[PackageRecord]: Selected package records preserving source order.

    Raises:
        ValueError: When any selection does not resolve to a tracked package.
    """
    normalized = {item.strip().lower() for item in selections if str(item).strip()}
    if not normalized:
        return list(packages)

    resolved: List[PackageRecord] = []
    matched: set = set()
    for package in packages:
        aliases = {package.name.lower(), package.directory_name.lower()}
        if aliases.isdisjoint(normalized):
            continue
        resolved.append(package)
        matched.update(aliases.intersection(normalized))

    missing = sorted(normalized.difference(matched))
    if missing:
        message = 'Unknown package(s): {0}'.format(', '.join(missing))
        raise ValueError(message)
    return resolved
