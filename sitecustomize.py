"""Coverage auto-start hook for subprocesses.

This is a no-op unless COVERAGE_PROCESS_START is set in the environment.
"""

import atexit
import os
import sys
from pathlib import Path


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
    repo_root = Path(__file__).resolve().parent
    target = repo_root / 'var' / 'cache' / 'pycache'
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    os.environ.setdefault('PYTHONPYCACHEPREFIX', str(target))
    sys.pycache_prefix = str(target)


def _needs_hypothesis_override(value: str) -> bool:
    """Return whether hypothesis override."""
    normalized = value.replace('\\', '/')
    return '/.hypothesis' in normalized or normalized.endswith('.hypothesis')


def _configure_hypothesis_storage() -> None:
    """Configure hypothesis storage."""
    current = os.environ.get('HYPOTHESIS_STORAGE_DIRECTORY')
    if current and not _needs_hypothesis_override(current):
        return
    repo_root = Path(__file__).resolve().parent
    target = repo_root / 'var' / 'cache' / 'hypothesis'
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    os.environ['HYPOTHESIS_STORAGE_DIRECTORY'] = str(target)


def _cleanup_self_pycache() -> None:
    """Clean up self pycache."""
    cached = globals().get('__cached__')
    if not cached:
        return
    cached_path = Path(cached)
    repo_root = Path(__file__).resolve().parent
    try:
        cached_path.relative_to(repo_root)
    except ValueError:
        return
    if cached_path.parent.name != '__pycache__':
        return
    try:
        cached_path.unlink()
    except OSError:
        return
    try:
        next(cached_path.parent.iterdir())
    except StopIteration:
        try:
            cached_path.parent.rmdir()
        except OSError:
            return


def _register_pycache_cleanup() -> None:
    """Register pycache cleanup."""
    pycache_dir = Path(__file__).resolve().parent / '__pycache__'

    def _cleanup() -> None:
        if not pycache_dir.exists():
            return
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

    atexit.register(_cleanup)


def _start_coverage() -> None:
    """Start coverage."""
    if not os.environ.get('COVERAGE_PROCESS_START'):
        return
    try:
        import coverage
    except ImportError:
        return
    try:
        coverage.process_startup()
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return


_configure_bytecode_policy()
_configure_pycache_prefix()
_configure_hypothesis_storage()
_cleanup_self_pycache()
_register_pycache_cleanup()
_start_coverage()
