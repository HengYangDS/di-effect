"""Pytest configuration for di-effect."""

pytest_plugins = ['di_effect_test.fixtures']

import importlib.util
import os
import sqlite3
import sys
import types
import warnings
from typing import List
from pathlib import Path

import pytest

from tests._allure import dynamic_epic
from tests._allure import dynamic_feature
from tests._allure import dynamic_label
from tests._allure import dynamic_parent_suite
from tests._allure import dynamic_story
from tests._allure import dynamic_sub_suite
from tests._allure import dynamic_suite
from tests._allure import dynamic_tag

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

_SQLITE_CONNECTIONS: List[sqlite3.Connection] = []
_SQLITE_CONNECT = sqlite3.connect

warnings.filterwarnings(
    'once',
    category=DeprecationWarning,
    module=r'pytest_asyncio(\.|$)',
)


def _track_sqlite_connect(*args, **kwargs):
    conn = _SQLITE_CONNECT(*args, **kwargs)
    _SQLITE_CONNECTIONS.append(conn)
    return conn


sqlite3.connect = _track_sqlite_connect
sqlite3.dbapi2.connect = _track_sqlite_connect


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


def _truthy_env(name: str) -> bool:
    raw = os.getenv(name, '')
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _missing_env_vars(names):
    missing = []
    for name in names:
        if not os.getenv(name):
            missing.append(name)
    return missing


def _missing_optional_modules(names):
    missing = []
    for name in names:
        if importlib.util.find_spec(name) is None:
            missing.append(name)
    return missing


def _marker_values(marker, kw_key: str) -> List[str]:
    if not marker:
        return []
    values = []
    if marker.args:
        values.extend(marker.args)
    values.extend(marker.kwargs.get(kw_key, []))
    ordered = []
    seen = set()
    for value in values:
        text = str(value).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        ordered.append(text)
    return ordered


def _has_allure_label(item, label_type: str) -> bool:
    for marker in item.iter_markers(name='allure_label'):
        if marker.kwargs.get('label_type') == label_type and marker.args:
            return True
    return False


def _normalize_module_name(stem: str) -> str:
    if stem.startswith('test_'):
        return stem[5:]
    return stem


def _resolve_layer_key(parts):
    for key in ('unit', 'integration', 'e2e', 'property', 'benchmark', 'benchmarks'):
        if key in parts:
            return key
    return None


def _resolve_component(parts, layer_key):
    if not layer_key:
        return None
    try:
        idx = parts.index(layer_key)
    except ValueError:
        return None
    if idx + 1 < len(parts):
        candidate = parts[idx + 1]
        if candidate.endswith('.py'):
            return None
        return candidate
    return None


def pytest_collection_modifyitems(config, items):
    enable_property = _truthy_env('DI_EFFECT_PROPERTY_TESTS')
    enable_legacy = _truthy_env('DI_EFFECT_LEGACY_TESTS')
    deselected = []
    selected = []
    for item in items:
        if not enable_property and item.get_closest_marker('property'):
            deselected.append(item)
            continue
        if not enable_legacy and item.get_closest_marker('legacy'):
            deselected.append(item)
            continue
        requires_env = item.get_closest_marker('requires_env')
        if requires_env:
            required = _marker_values(requires_env, 'names')
            if _missing_env_vars(required):
                deselected.append(item)
                continue
        requires_optional = item.get_closest_marker('requires_optional')
        if requires_optional:
            required = _marker_values(requires_optional, 'modules')
            if _missing_optional_modules(required):
                deselected.append(item)
                continue
        selected.append(item)
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected

    for item in items:
        path = Path(str(item.fspath)).resolve()
        parts = [part.lower() for part in path.parts]
        if 'tests' in parts and 'unit' in parts:
            item.add_marker('unit')
        if 'tests' in parts and 'integration' in parts:
            item.add_marker('integration')
        if 'tests' in parts and 'e2e' in parts:
            item.add_marker('e2e')
        if 'tests' in parts and ('benchmark' in parts or 'benchmarks' in parts):
            item.add_marker('benchmark')


def pytest_runtest_setup(item):
    path = Path(str(item.fspath)).resolve()
    parts = [part.lower() for part in path.parts]
    layer_key = _resolve_layer_key(parts)
    if not layer_key:
        return
    layer = 'E2E' if layer_key == 'e2e' else layer_key.capitalize()
    component = _resolve_component(parts, layer_key)
    module_name = _normalize_module_name(path.stem)
    feature_name = component or module_name

    dynamic_parent_suite(layer)
    dynamic_label('layer', layer_key)
    dynamic_tag(layer_key)
    if not _has_allure_label(item, 'epic'):
        dynamic_epic(layer)
    if not _has_allure_label(item, 'feature'):
        dynamic_feature(feature_name)

    if component:
        dynamic_suite(component)
        dynamic_sub_suite(module_name)
        dynamic_label('component', component)
        if not _has_allure_label(item, 'story'):
            dynamic_story(module_name)
    else:
        dynamic_suite(module_name)
    dynamic_label('module', module_name)

    for marker_name in ('property', 'legacy', 'slow'):
        if item.get_closest_marker(marker_name):
            dynamic_tag(marker_name)

    requires_env = _marker_values(item.get_closest_marker('requires_env'), 'names')
    if requires_env:
        dynamic_label('requires_env', ','.join(requires_env))
        dynamic_tag('requires_env')

    requires_optional = _marker_values(item.get_closest_marker('requires_optional'), 'modules')
    if requires_optional:
        dynamic_label('requires_optional', ','.join(requires_optional))
        dynamic_tag('requires_optional')


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    for conn in _SQLITE_CONNECTIONS:
        try:
            conn.close()
        except Exception:
            continue
    _SQLITE_CONNECTIONS[:] = []


@pytest.fixture
def temp_path(tmp_path):
    return tmp_path
