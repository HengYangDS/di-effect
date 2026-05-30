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
from collections.abc import Callable
from pathlib import Path

from repo_path_bootstrap import bootstrap_repo_paths
from repo_path_bootstrap import cleanup_root_pycache

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parent

# ============================================================================
# Types and Constants
# ============================================================================

_COVERAGE_ENV = 'COVERAGE_PROCESS_START'
_HYPOTHESIS_ENV = 'HYPOTHESIS_STORAGE_DIRECTORY'

# ============================================================================
# Private Helpers
# ============================================================================

# Optional Hooks


def _run_optional_startup_hook(hook: Callable[[], None]) -> None:
    """Run one dependency-backed startup hook without breaking Python startup."""
    try:
        hook()
    except ImportError:
        return


# Logging


def _configure_emit_line() -> None:
    """Expose emit_line globally for repo command utilities."""
    if hasattr(builtins, 'emit_line'):
        return
    try:
        from di_effect_tooling.cli.reporting.output import emit_line
    except ImportError:
        return
    builtins.emit_line = emit_line


# Hypothesis Storage


def _configure_hypothesis_storage() -> None:
    """Configure hypothesis storage."""
    try:
        from di_effect_tooling.repo.paths.state.cache import resolve_hypothesis_dir
        from di_effect_tooling.repo.runtime.paths.pythonpath import (
            needs_hypothesis_storage_override,
        )
    except ImportError:
        return

    current = os.environ.get(_HYPOTHESIS_ENV)
    if current and not needs_hypothesis_storage_override(current):
        return

    target = resolve_hypothesis_dir(_REPO_ROOT)
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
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


def _cleanup_self_pycache() -> None:
    """Clean up self pycache."""
    cleanup_root_pycache(_REPO_ROOT)


def _register_pycache_cleanup() -> None:
    """Register pycache cleanup."""

    def _cleanup() -> None:
        cleanup_root_pycache(_REPO_ROOT)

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
    bootstrap_repo_paths(_REPO_ROOT)
    _run_optional_startup_hook(_configure_emit_line)
    _run_optional_startup_hook(_configure_hypothesis_storage)
    _suppress_third_party_warnings()
    _cleanup_self_pycache()
    _register_pycache_cleanup()
    _run_optional_startup_hook(_start_coverage)


# ============================================================================
# Module State
# ============================================================================

_run_startup()
