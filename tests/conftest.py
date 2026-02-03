"""Pytest configuration for di-effect."""

import importlib.util
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIRS = [ROOT]

packages_root = ROOT / 'packages'
if packages_root.exists():
    for pkg_dir in sorted(packages_root.glob('di-effect-*')):
        src_dir = pkg_dir / 'src'
        if src_dir.exists():
            PACKAGE_DIRS.append(src_dir)

for path in PACKAGE_DIRS:
    sys.path.insert(0, str(path))


def _install_dolphindb_stub() -> None:
    if importlib.util.find_spec('dolphindb') is not None:
        return
    module = types.ModuleType('dolphindb')

    class _Session:
        def connect(self, *_args, **_kwargs):
            return None

        def close(self):
            return None

    def session():
        return _Session()

    module.Session = _Session
    module.session = session
    sys.modules['dolphindb'] = module


_install_dolphindb_stub()


def pytest_addoption(parser):
    parser.addini(
        'asyncio_default_fixture_loop_scope',
        'Default event loop scope for pytest-asyncio fixtures.',
        default='function',
    )


@pytest.fixture
def temp_path(tmp_path):
    return tmp_path
