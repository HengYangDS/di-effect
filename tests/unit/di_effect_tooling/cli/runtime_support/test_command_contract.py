"""Contract tests for single-command CLI entrypoints."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[5]


def _single_command_entrypoint_modules(root: Path) -> Tuple[Path, ...]:
    source_root = root / 'packages/di-effect-tooling/src/di_effect_tooling'
    return tuple(
        path
        for path in sorted(source_root.rglob('*.py'))
        if 'build_single_command_entrypoint(' in path.read_text(encoding='utf-8')
        and path != source_root / 'cli/runtime_support/command.py'
    )


def _registered_modules() -> Set[str]:
    return {
        bound_module
        for spec in iter_command_plane_command_specs()
        for bound_module in spec.bound_modules
    }


def _module_name(root: Path, path: Path) -> str:
    source_root = root / 'packages/di-effect-tooling/src'
    return path.relative_to(source_root).with_suffix('').as_posix().replace('/', '.')


# ============================================================================
# Tests
# ============================================================================


def test_single_command_entrypoint_modules_are_command_plane_registered() -> None:
    root = _repo_root()
    registered_modules = _registered_modules()
    missing = []
    for path in _single_command_entrypoint_modules(root):
        if _module_name(root, path) not in registered_modules:
            missing.append(path.relative_to(root).as_posix())

    assert missing == []
