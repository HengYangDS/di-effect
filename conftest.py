"""Repository-level pytest configuration."""

import os
import shutil
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

import pytest

_REPO_ROOT = Path(__file__).resolve().parent
_DEFAULT_BENCHMARK_STORAGE = 'var/benchmarks'
_BENCHMARK_STORAGE = str((_REPO_ROOT / _DEFAULT_BENCHMARK_STORAGE).resolve())


def _format_benchmark_storage(value: str) -> str:
    if not value:
        return _BENCHMARK_STORAGE
    if value.startswith('file://'):
        parsed = urlparse(value)
        if parsed.scheme == 'file':
            path = url2pathname(parsed.path)
            if parsed.netloc and parsed.netloc not in ('', 'localhost'):
                path = f'//{parsed.netloc}{path}'
            if path:
                return str(Path(path).resolve())
            return _BENCHMARK_STORAGE
    if '://' in value:
        return value
    path = Path(value)
    if not path.is_absolute():
        path = _REPO_ROOT / value
    return str(path.resolve())


def _ensure_benchmark_storage_env(storage: str) -> None:
    current = os.environ.get('PYTEST_BENCHMARK_STORAGE')
    if current and not _needs_storage_override(current):
        return
    os.environ['PYTEST_BENCHMARK_STORAGE'] = storage


def pytest_addoption(parser) -> None:
    parser.addini(
        'benchmark_storage',
        'Benchmark storage path or URI used by pytest-benchmark.',
        default=_DEFAULT_BENCHMARK_STORAGE,
    )


def _needs_storage_override(value: str) -> bool:
    normalized = value.replace('\\', '/')
    return '/.benchmarks' in normalized or normalized.endswith('.benchmarks')


def _normalize_benchmark_session_storage(config, storage: str) -> None:  # noqa: C901
    session = getattr(config, '_benchmarksession', None)
    if session is None:
        return
    current = getattr(session, 'storage', None)
    if current is None:
        return
    current_path = getattr(current, 'path', None)
    if current_path is None:
        return
    root = getattr(config, 'rootpath', None) or getattr(config, 'rootdir', None) or _REPO_ROOT
    try:
        root_path = Path(root)
    except TypeError:
        root_path = Path(str(root))
    root_path = root_path.resolve()
    try:
        candidate = Path(current_path)
    except TypeError:
        candidate = Path(str(current_path))
    if not candidate.is_absolute():
        candidate = (root_path / candidate).resolve()
    else:
        candidate = candidate.resolve()
    if candidate.name != '.benchmarks':
        return
    if candidate.parent != root_path:
        return
    try:
        from pytest_benchmark.utils import load_storage
    except ImportError:
        return
    session.storage = load_storage(
        storage,
        logger=session.logger,
        default_machine_id=session.machine_id,
        netrc=config.getoption('benchmark_netrc'),
    )
    if candidate.exists():
        shutil.rmtree(candidate, ignore_errors=True)


def _cleanup_root_benchmarks() -> None:
    candidate = _REPO_ROOT / '.benchmarks'
    if not candidate.exists():
        return
    if candidate.is_dir():
        shutil.rmtree(candidate, ignore_errors=True)
    else:
        try:
            candidate.unlink()
        except OSError:
            return


def _cleanup_root_pycache() -> None:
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


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config) -> None:
    _configure_basetemp(config)
    if not hasattr(config.option, 'benchmark_storage'):
        return
    storage = config.option.benchmark_storage
    if not storage or _needs_storage_override(storage):
        storage = _format_benchmark_storage(config.getini('benchmark_storage'))
        config.option.benchmark_storage = storage
    _ensure_benchmark_storage_env(storage)
    _cleanup_root_benchmarks()
    _cleanup_root_pycache()


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session) -> None:
    config = session.config
    if not hasattr(config.option, 'benchmark_storage'):
        return
    storage = config.option.benchmark_storage
    if not storage or _needs_storage_override(storage):
        storage = _format_benchmark_storage(config.getini('benchmark_storage'))
        config.option.benchmark_storage = storage
    _normalize_benchmark_session_storage(config, storage)
    _cleanup_root_benchmarks()


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus) -> None:  # noqa: ARG001
    _cleanup_root_benchmarks()
    _cleanup_root_pycache()
