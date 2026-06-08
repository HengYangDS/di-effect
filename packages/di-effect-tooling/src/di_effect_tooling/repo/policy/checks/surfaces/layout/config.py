"""Config layout policy checks.

Responsibility: validate tracked `.config` layout against config-layout policy.
Usage: import from the package-owned config-layout CLI.
Boundary: filesystem shape validation only; policy loading lives in `repo.config.layout_policy`.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.repo.config.layout_policy import CI_ALLOWED_DIRS
from di_effect_tooling.repo.config.layout_policy import CI_ALLOWED_FILES
from di_effect_tooling.repo.config.layout_policy import CI_ALLOWED_SUBDIR_DIRS
from di_effect_tooling.repo.config.layout_policy import CI_ALLOWED_SUBDIR_FILES
from di_effect_tooling.repo.config.layout_policy import CI_FORBIDDEN_PATHS
from di_effect_tooling.repo.config.layout_policy import CI_REQUIRED_FILES
from di_effect_tooling.repo.config.layout_policy import CONFIG_ALLOWED_DIRS
from di_effect_tooling.repo.config.layout_policy import CONFIG_ALLOWED_FILES
from di_effect_tooling.repo.config.layout_policy import LINT_ALLOWED_DIRS
from di_effect_tooling.repo.config.layout_policy import LINT_ALLOWED_FILES
from di_effect_tooling.repo.config.layout_policy import LINT_ALLOWED_SUBDIR_FILES
from di_effect_tooling.repo.config.layout_policy import LINT_FORBIDDEN_PATHS
from di_effect_tooling.repo.config.layout_policy import LINT_REQUIRED_FILES
from di_effect_tooling.repo.config.layout_policy import TOOLING_REPO_DIR
from di_effect_tooling.repo.config.layout_policy import TOOLING_REPO_REQUIRED_FILES

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Config layout'
CHECK_HINT = (
    'move files to the governed .config layout or update .config/tooling/repo/config_layout.toml'
)
_REQUIRED_ENTRY_PARTS = 2

# ============================================================================
# Public API
# ============================================================================


def collect_config_layout_issues(root: Path) -> list[str]:
    """Collect config-layout policy issues for one repository root."""
    issues: list[str] = []
    config_root = root / '.config'
    if not config_root.is_dir():
        return ['.config directory is required']

    _check_directory_entries(
        issues,
        config_root,
        label='.config',
        allowed_dirs=_string_tuple(CONFIG_ALLOWED_DIRS),
        allowed_files=_string_tuple(CONFIG_ALLOWED_FILES),
    )
    _check_lint_layout(issues, root, config_root / 'lint')
    _check_ci_layout(issues, root, config_root / 'ci')
    _check_tooling_repo_required(issues, root)
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _check_lint_layout(issues: list[str], root: Path, lint_root: Path) -> None:
    if not lint_root.is_dir():
        issues.append('.config/lint directory is required')
        return
    _check_directory_entries(
        issues,
        lint_root,
        label='.config/lint',
        allowed_dirs=_string_tuple(LINT_ALLOWED_DIRS),
        allowed_files=_string_tuple(LINT_ALLOWED_FILES),
    )
    _check_required_paths(issues, root, _string_tuple(LINT_REQUIRED_FILES), label='lint required')
    _check_forbidden_paths(issues, root, _string_tuple(LINT_FORBIDDEN_PATHS))

    allowed_by_subdir = _subdir_allowed_files()
    for name, allowed_files in sorted(allowed_by_subdir.items()):
        path = lint_root / name
        if path.is_dir():
            _check_directory_entries(
                issues,
                path,
                label=f'.config/lint/{name}',
                allowed_dirs=(),
                allowed_files=allowed_files,
            )


def _check_ci_layout(issues: list[str], root: Path, ci_root: Path) -> None:
    if not ci_root.is_dir():
        issues.append('.config/ci directory is required')
        return
    _check_directory_entries(
        issues,
        ci_root,
        label='.config/ci',
        allowed_dirs=_string_tuple(CI_ALLOWED_DIRS),
        allowed_files=_string_tuple(CI_ALLOWED_FILES),
    )
    _check_required_paths(issues, root, _string_tuple(CI_REQUIRED_FILES), label='ci required')
    _check_forbidden_paths(issues, root, _string_tuple(CI_FORBIDDEN_PATHS))

    allowed_files_by_subdir = _mapping_string_tuples(CI_ALLOWED_SUBDIR_FILES)
    allowed_dirs_by_subdir = _mapping_string_tuples(CI_ALLOWED_SUBDIR_DIRS)
    for name in sorted(set(allowed_files_by_subdir) | set(allowed_dirs_by_subdir)):
        path = ci_root / name
        if not path.is_dir():
            issues.append(f'.config/ci/{name} directory is required')
            continue
        _check_directory_entries(
            issues,
            path,
            label=f'.config/ci/{name}',
            allowed_dirs=allowed_dirs_by_subdir.get(name, ()),
            allowed_files=allowed_files_by_subdir.get(name, ()),
        )


def _check_tooling_repo_required(issues: list[str], root: Path) -> None:
    tooling_root = root / _path_value(TOOLING_REPO_DIR)
    if not tooling_root.is_dir():
        issues.append(f'{format_path(tooling_root, root, resolve=True)} directory is required')
        return
    required_paths = tuple(str(path) for path, _label in _required_entries())
    _check_required_paths(
        issues,
        root,
        (f'{format_path(tooling_root, root, resolve=True)}/{path}' for path in required_paths),
        label='tooling repo required',
    )


def _check_directory_entries(
    issues: list[str],
    directory: Path,
    *,
    label: str,
    allowed_dirs: tuple[str, ...],
    allowed_files: tuple[str, ...],
) -> None:
    allowed_dir_names = set(allowed_dirs)
    allowed_file_names = set(allowed_files)
    for entry in sorted(directory.iterdir(), key=lambda item: item.name):
        if entry.is_dir():
            if entry.name not in allowed_dir_names:
                issues.append(f'{label}/{entry.name} is not an allowed directory')
            continue
        if entry.is_file():
            if entry.name not in allowed_file_names:
                issues.append(f'{label}/{entry.name} is not an allowed file')
            continue
        issues.append(f'{label}/{entry.name} is not a regular file or directory')


def _check_required_paths(
    issues: list[str],
    root: Path,
    paths: Iterable[str],
    *,
    label: str,
) -> None:
    issues.extend(
        f'{label} path is missing: {rel_path}'
        for rel_path in paths
        if not (root / rel_path).exists()
    )


def _check_forbidden_paths(issues: list[str], root: Path, paths: Iterable[str]) -> None:
    issues.extend(
        f'forbidden config path exists: {rel_path}'
        for rel_path in paths
        if (root / rel_path).exists()
    )


def _required_entries() -> tuple[tuple[str, str], ...]:
    value = TOOLING_REPO_REQUIRED_FILES
    if not isinstance(value, tuple):
        return ()
    rows = []
    for item in value:
        if not isinstance(item, tuple) or len(item) != _REQUIRED_ENTRY_PARTS:
            continue
        path, label = item
        if isinstance(path, str) and isinstance(label, str):
            rows.append((path, label))
    return tuple(rows)


def _subdir_allowed_files() -> dict[str, tuple[str, ...]]:
    value = LINT_ALLOWED_SUBDIR_FILES
    if not isinstance(value, dict):
        return {}
    return {
        str(name): _string_tuple(files) for name, files in value.items() if isinstance(name, str)
    }


def _mapping_string_tuples(value: object) -> dict[str, tuple[str, ...]]:
    if not isinstance(value, dict):
        return {}
    return {
        str(name): _string_tuple(items) for name, items in value.items() if isinstance(name, str)
    }


def _string_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, tuple):
        return tuple(str(item) for item in value if isinstance(item, str))
    if isinstance(value, list):
        return tuple(str(item) for item in value if isinstance(item, str))
    return ()


def _path_value(value: object) -> Path:
    if isinstance(value, Path):
        return value
    return Path(str(value))
