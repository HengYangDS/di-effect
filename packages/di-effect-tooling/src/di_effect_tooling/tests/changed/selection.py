"""Changed-file selection orchestration for changed-scope test runs.

Responsibility: map changed files to the smallest trustworthy test target set.
Usage: import from the changed runtime and focused selection tests.
Boundary: selection only; no CLI parsing or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.repo.layout.workspace import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout.workspace import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout.workspace import TESTS_DIRNAME
from di_effect_tooling.repo.runtime.paths.globs import matches_path_glob

from .common import normalize_path
from .common import unique_existing_paths
from .targets.package import _collect_package_test_files
from .targets.package import _package_test_roots
from .targets.surface import _collect_command_plane_contract_tests
from .targets.surface import _collect_executable_surface_tests
from .targets.surface import _collect_hook_tests
from .targets.surface import _collect_test_path_targets
from .targets.tool import _collect_tool_test_files
from .targets.tool import _map_tool_tests

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_precise_targets(root: Path, path: str) -> list[Path]:
    selected: list[Path] = []
    selected.extend(_collect_test_path_targets(root, path))
    selected.extend(_collect_hook_tests(root, path))
    selected.extend(_collect_executable_surface_tests(root, path))
    selected.extend(_collect_command_plane_contract_tests(root, path))
    selected.extend(_collect_package_test_files(root, path))
    selected.extend(_collect_tool_test_files(root, path))
    return unique_existing_paths(selected)


def _collect_fallback_targets(root: Path, path: str) -> list[Path]:
    if matches_path_glob(path, f'{EXAMPLES_DIRNAME}/**'):
        integration_path = root / TESTS_DIRNAME / 'integration'
        return [integration_path] if integration_path.exists() else []
    if matches_path_glob(path, f'{PACKAGES_DIRNAME}/**'):
        parts = path.split('/')
        if len(parts) > 1:
            return _package_test_roots(root, parts[1])
    if matches_path_glob(path, 'tools/**'):
        return _map_tool_tests(root, path)
    return []


def _collect_tests(
    root: Path,
    files: Sequence[str],
    include_integration: bool,
    include_e2e: bool,
) -> set[Path]:
    selected: set[Path] = set()
    for raw_path in files:
        path = normalize_path(raw_path)
        precise_targets = _collect_precise_targets(root, path)
        if precise_targets:
            selected.update(precise_targets)
            continue
        selected.update(_collect_fallback_targets(root, path))
    if include_integration:
        selected.add(root / TESTS_DIRNAME / 'integration')
    if include_e2e:
        selected.add(root / TESTS_DIRNAME / 'e2e')
    return {path for path in selected if path.exists()}
