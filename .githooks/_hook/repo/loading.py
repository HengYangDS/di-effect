"""Hook-safe repo loading core."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from types import ModuleType
from typing import Iterator
from typing import List
from typing import Optional
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
_PACKAGES_DIR = REPO_ROOT / 'packages'
_STDLIB_TEXT_MODULE_NAME = 'di_effect_stdlib.io.text'
_TOOLING_COMMANDS_MODULE_NAME = 'di_effect_tooling.process.commands.results.access'
_MODULE_FILENAME_SUFFIX = '.py'
_PACKAGE_INIT_FILENAME = '__init__.py'
_REPO_IMPORT_PATHS = (
    tuple(
        [str(REPO_ROOT)]
        + [
            str(src)
            for entry in sorted(_PACKAGES_DIR.iterdir())
            for src in [entry / 'src']
            if src.is_dir()
        ]
    )
    if _PACKAGES_DIR.is_dir()
    else (str(REPO_ROOT),)
)

# ============================================================================
# Public API
# ============================================================================


def ensure_repo_import_paths(root: Optional[Path] = None) -> None:
    """Prepend canonical repo import roots for hook-side module loading."""
    _prepend_repo_import_paths(root)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_stdlib_text_module() -> ModuleType:
    """Load the canonical repo stdlib text helpers."""
    return _load_repo_file_module(
        module_name='_repo_stdlib_text',
        import_name=_STDLIB_TEXT_MODULE_NAME,
        failure_message=f'Failed to load stdlib text helpers from {_STDLIB_TEXT_MODULE_NAME}',
    )


def _load_tooling_commands_module() -> ModuleType:
    """Load the canonical repo tooling command helpers."""
    return _load_repo_file_module(
        module_name='_repo_tooling_commands',
        import_name=_TOOLING_COMMANDS_MODULE_NAME,
        failure_message=f'Failed to load tooling command helpers from {_TOOLING_COMMANDS_MODULE_NAME}',
    )


@lru_cache(maxsize=None)
def _load_repo_file_module(
    *,
    module_name: str,
    import_name: str,
    failure_message: str = '',
) -> ModuleType:
    """Load one file-backed repo helper module by canonical import name."""
    module_path = _resolve_repo_file_module_path(import_name)
    with _repo_import_scope():
        try:
            spec = importlib.util.spec_from_file_location(module_name, module_path)
            if spec is None or spec.loader is None:
                raise ImportError('Could not resolve repo helper module by path.')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        except (AttributeError, ImportError, OSError, ValueError) as exc:
            if failure_message:
                raise ImportError(failure_message) from exc
            raise


def _resolve_repo_file_module_path(import_name: str) -> Path:
    """Resolve one file-backed canonical repo import name to the current-worktree path."""
    for root_text in _repo_import_paths():
        root = Path(root_text)
        for relative_path in _repo_module_relative_paths(import_name):
            candidate = (root / relative_path).resolve()
            if candidate.is_file():
                return candidate
    message = f'Unable to resolve repo helper module: {import_name}'
    raise FileNotFoundError(message)


def _repo_module_relative_paths(import_name: str) -> Tuple[Path, Path]:
    """Return concrete module and package-init candidates for one import name."""
    parts = tuple(token.strip() for token in str(import_name or '').split('.') if token.strip())
    if not parts:
        raise ValueError('Repo helper import name must be non-empty.')
    return (
        Path(*parts).with_suffix(_MODULE_FILENAME_SUFFIX),
        Path(*parts) / _PACKAGE_INIT_FILENAME,
    )


def _import_repo_module(import_name: str, *, root: Optional[Path] = None) -> ModuleType:
    """Import one canonical repo module inside a temporary repo import scope."""
    with _repo_import_scope(root):
        return importlib.import_module(import_name)


@contextmanager
def _repo_import_scope(root: Optional[Path] = None) -> Iterator[None]:
    """Temporarily prepend canonical repo import roots for hook-side module loading."""
    added = _prepend_repo_import_paths(root)
    try:
        yield
    finally:
        for path in added:
            while path in sys.path:
                sys.path.remove(path)


def _prepend_repo_import_paths(root: Optional[Path] = None) -> List[str]:
    """Prepend canonical repo import roots and return paths added by this call."""
    added: List[str] = []
    for path in reversed(_repo_import_paths(root)):
        if path not in sys.path:
            sys.path.insert(0, path)
            added.append(path)
    return added


def _repo_import_paths(root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return canonical repo import roots for hook-side module loading."""
    if root is None:
        return _REPO_IMPORT_PATHS
    repo_root = (root or REPO_ROOT).resolve()
    paths = [str(repo_root)]
    packages_dir = repo_root / 'packages'
    if not packages_dir.is_dir():
        return tuple(paths)
    for entry in sorted(packages_dir.iterdir()):
        src = entry / 'src'
        if src.is_dir():
            paths.append(str(src))
    return tuple(paths)
