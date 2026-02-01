"""Pytest configuration for di-effect."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIRS = [
    ROOT,
    ROOT / 'packages' / 'di-effect-core' / 'src',
    ROOT / 'packages' / 'di-effect-compat' / 'src',
    ROOT / 'packages' / 'di-effect-stdlib' / 'src',
    ROOT / 'packages' / 'di-effect-fp' / 'src',
    ROOT / 'packages' / 'di-effect-perf' / 'src',
    ROOT / 'packages' / 'di-effect-observability' / 'src',
    ROOT / 'packages' / 'di-effect-data' / 'src',
    ROOT / 'packages' / 'di-effect-orchestration' / 'src',
]

for path in PACKAGE_DIRS:
    sys.path.insert(0, str(path))


def pytest_addoption(parser):
    parser.addini(
        'asyncio_default_fixture_loop_scope',
        'Default event loop scope for pytest-asyncio fixtures.',
        default='function',
    )


@pytest.fixture
def temp_path(tmp_path):
    return tmp_path
