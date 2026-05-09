"""Module-layout import-owner collision helpers.

Responsibility: detect filesystem shapes that create parallel Python import owners.
Usage: import from module-layout checker paths that need file-local import-owner validation.
Boundary: import-owner collisions only; no AST, size, import-order, or export analysis.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


def module_package_collision_violations(root: Path, path: Path) -> List[str]:
    """Return violations for sibling ``name.py`` and ``name/__init__.py`` owners."""
    collision = _module_package_collision(root, path)
    if collision is None:
        return []
    return [_module_package_collision_message(root, collision)]


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ModulePackageCollision:
    """Sibling module/package paths that claim one import owner name."""

    module_path: Path
    package_init_path: Path


def _module_package_collision(root: Path, path: Path) -> Optional[_ModulePackageCollision]:
    """Return the colliding module/package owner paths for one governed path."""
    absolute_root = root.resolve()
    collision = _candidate_module_package_collision(path.resolve())
    if collision is None or not _collision_exists_inside_root(collision, absolute_root):
        return None
    return collision


def _candidate_module_package_collision(path: Path) -> Optional[_ModulePackageCollision]:
    """Return the sibling owner pair implied by one Python path."""
    if path.name == '__init__.py':
        return _ModulePackageCollision(
            module_path=path.parent.with_suffix('.py'),
            package_init_path=path,
        )
    if path.suffix == '.py':
        return _ModulePackageCollision(
            module_path=path,
            package_init_path=path.with_suffix('') / '__init__.py',
        )
    return None


def _collision_exists_inside_root(collision: _ModulePackageCollision, root: Path) -> bool:
    """Return whether both collision owners exist under the repository root."""
    return (
        collision.module_path.is_file()
        and collision.package_init_path.is_file()
        and _is_relative_to(collision.module_path, root)
        and _is_relative_to(collision.package_init_path, root)
    )


def _module_package_collision_message(
    root: Path,
    collision: _ModulePackageCollision,
) -> str:
    """Return one module/package import-owner collision message."""
    absolute_root = root.resolve()
    module_rel = collision.module_path.relative_to(absolute_root).as_posix()
    package_rel = collision.package_init_path.relative_to(absolute_root).as_posix()
    return (
        'Module/package import-owner collision is not allowed: '
        f'{module_rel} and {package_rel} both claim the same module name; keep exactly '
        'one owner and move behavior into semantic submodules'
    )


def _is_relative_to(path: Path, root: Path) -> bool:
    """Return whether ``path`` is under ``root`` on supported Python versions."""
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True
