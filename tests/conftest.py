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


def _install_kafka_stub() -> None:
    try:
        import kafka  # noqa: F401
        return
    except Exception:
        pass

    module = types.ModuleType('kafka')

    class KafkaConsumer:
        def __init__(self, *topics, **kwargs):
            self.topics = tuple(topics)
            self.kwargs = kwargs

        def close(self):
            return None

    class KafkaProducer:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def close(self):
            return None

    module.KafkaConsumer = KafkaConsumer
    module.KafkaProducer = KafkaProducer
    sys.modules['kafka'] = module


_install_kafka_stub()


def pytest_addoption(parser):
    parser.addini(
        'asyncio_default_fixture_loop_scope',
        'Default event loop scope for pytest-asyncio fixtures.',
        default='function',
    )


@pytest.fixture
def temp_path(tmp_path):
    return tmp_path
