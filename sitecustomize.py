"""Repo startup hooks for cache placement and coverage.

Responsibility: configure cache directories, sys.path, and coverage startup.
Usage: auto-imported by Python as sitecustomize during interpreter startup.
Boundary: does not perform network I/O or user-facing logging.
"""

# ============================================================================
# Imports
# ============================================================================

import atexit
import builtins
import os
import sys
import warnings
from pathlib import Path
from typing import Optional

# ============================================================================
# Config
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parent
_CACHE_ROOT = _REPO_ROOT / 'var' / 'cache'
_PYCACHE_DIR = _REPO_ROOT / '__pycache__'
_COVERAGE_ENV = 'COVERAGE_PROCESS_START'
_HYPOTHESIS_ENV = 'HYPOTHESIS_STORAGE_DIRECTORY'
_PYCACHE_ENV = 'PYTHONPYCACHEPREFIX'

# ============================================================================
# Helpers
# ============================================================================


# Cache Setup


def _ensure_cache_dir(subpath: str) -> Optional[Path]:
    """Ensure a cache directory exists under var/cache."""
    target = _CACHE_ROOT / subpath
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    return target


def _configure_bytecode_policy() -> None:
    """Configure bytecode policy."""
    if sys.version_info < (3, 14):
        return

    sys.dont_write_bytecode = True
    os.environ.setdefault('PYTHONDONTWRITEBYTECODE', '1')


def _configure_pycache_prefix() -> None:
    """Configure pycache prefix."""
    if not hasattr(sys, 'pycache_prefix'):
        return
    if sys.pycache_prefix:
        return

    current = os.environ.get(_PYCACHE_ENV)
    if current:
        try:
            Path(current).mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        sys.pycache_prefix = current
        return

    target = _ensure_cache_dir('pycache')
    if target is None:
        return
    os.environ.setdefault(_PYCACHE_ENV, str(target))
    sys.pycache_prefix = str(target)


# Repo Paths


def _configure_repo_paths() -> None:
    """Ensure repo root and package src paths are on sys.path."""
    root_value = str(_REPO_ROOT)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    packages_dir = _REPO_ROOT / 'packages'
    if not packages_dir.is_dir():
        return
    for entry in sorted(packages_dir.iterdir()):
        src = entry / 'src'
        if not src.is_dir():
            continue
        src_value = str(src)
        if src_value not in sys.path:
            sys.path.insert(0, src_value)


# Logging


def _configure_emit_line() -> None:
    """Expose emit_line globally for repo scripts."""
    if hasattr(builtins, 'emit_line'):
        return
    try:
        from di_effect_tooling.cli.output import emit_line
    except ImportError:
        return
    builtins.emit_line = emit_line


# Hypothesis Storage


def _needs_hypothesis_override(value: str) -> bool:
    """Return whether hypothesis override."""
    normalized = value.replace('\\', '/')
    return '/.hypothesis' in normalized or normalized.endswith('.hypothesis')


def _configure_hypothesis_storage() -> None:
    """Configure hypothesis storage."""
    current = os.environ.get(_HYPOTHESIS_ENV)
    if current and not _needs_hypothesis_override(current):
        return

    target = _ensure_cache_dir('hypothesis')
    if target is None:
        return
    os.environ[_HYPOTHESIS_ENV] = str(target)


# Warnings


def _suppress_third_party_warnings() -> None:
    """Suppress noisy third-party warnings under newer runtimes."""
    if sys.version_info < (3, 14):
        return
    warnings.filterwarnings(
        'ignore',
        message="'return' in a 'finally' block",
        category=SyntaxWarning,
        module=r'pluggy\._callers',
    )


# Cleanup


def _cleanup_pycache_dir(pycache_dir: Path, *, remove_all: bool) -> None:
    """Remove pycache entries and drop empty directories."""
    if not pycache_dir.exists():
        return

    if remove_all:
        for path in pycache_dir.glob('*.pyc'):
            try:
                path.unlink()
            except OSError:
                continue

    try:
        next(pycache_dir.iterdir())
    except StopIteration:
        try:
            pycache_dir.rmdir()
        except OSError:
            return
    except OSError:
        return


def _cleanup_self_pycache() -> None:
    """Clean up self pycache."""
    cached = globals().get('__cached__')
    if not cached:
        return

    cached_path = Path(cached)
    if cached_path.parent != _PYCACHE_DIR:
        return

    try:
        cached_path.unlink()
    except OSError:
        return
    _cleanup_pycache_dir(cached_path.parent, remove_all=False)


def _register_pycache_cleanup() -> None:
    """Register pycache cleanup."""
    pycache_dir = _PYCACHE_DIR

    def _cleanup() -> None:
        _cleanup_pycache_dir(pycache_dir, remove_all=True)

    atexit.register(_cleanup)


# Coverage


def _start_coverage() -> None:
    """Start coverage."""
    if not os.environ.get(_COVERAGE_ENV):
        return

    try:
        import coverage
    except ImportError:
        return

    try:
        coverage.process_startup()
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return


# Startup


def _run_startup() -> None:
    """Run the sitecustomize startup sequence."""
    _configure_bytecode_policy()
    _configure_pycache_prefix()
    _configure_repo_paths()
    _configure_emit_line()
    _configure_hypothesis_storage()
    _suppress_third_party_warnings()
    _cleanup_self_pycache()
    _register_pycache_cleanup()
    _start_coverage()


# ============================================================================
# Module State
# ============================================================================

_run_startup()
