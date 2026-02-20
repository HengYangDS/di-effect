"""Repository-level pytest configuration."""

import os
import shutil
import tempfile
import time
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent
BENCHMARK_STORAGE = _REPO_ROOT / 'var' / 'benchmarks'


def _cleanup_root_pycache() -> None:
    """Clean up root pycache."""
    candidate = _REPO_ROOT / '__pycache__'
    if not candidate.exists():
        return
    if candidate.is_dir():
        shutil.rmtree(candidate, ignore_errors=True)
    else:
        try:
            candidate.unlink()
        except OSError:
            return


def _configure_basetemp(config) -> None:
    """Configure basetemp."""
    basetemp = getattr(config.option, 'basetemp', None)
    if basetemp:
        base = Path(basetemp)
        if not base.is_absolute():
            base = (_REPO_ROOT / base).resolve()
    else:
        base = Path(tempfile.gettempdir()) / 'di-effect-pytest'
    if os.name == 'nt':
        base = Path(tempfile.gettempdir()) / 'di-effect-pytest'
    base.mkdir(parents=True, exist_ok=True)
    stamp = f'run-{os.getpid()}-{int(time.time() * 1000)}'
    config.option.basetemp = str(base / stamp)


def _configure_benchmark_storage(config) -> None:
    """Keep benchmark output under var/ to avoid root artifacts."""
    option = getattr(config, 'option', None)
    if option is None:
        return
    storage = getattr(option, 'benchmark_storage', None)
    if not storage or storage in {'.benchmarks', 'benchmarks'}:
        option.benchmark_storage = str(BENCHMARK_STORAGE)
    BENCHMARK_STORAGE.mkdir(parents=True, exist_ok=True)


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config) -> None:
    _configure_basetemp(config)
    _configure_benchmark_storage(config)
    _cleanup_root_pycache()


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus) -> None:
    _ = (session, exitstatus)
    _cleanup_root_pycache()
