"""Pytest configuration for di-effect."""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import importlib.util
import json
import os
import platform
import sqlite3
import subprocess
import sys
import time
import types
import warnings
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

import pytest

from tests._allure import attach_json
from tests._allure import attach_text
from tests._allure import dynamic_epic
from tests._allure import dynamic_feature
from tests._allure import dynamic_label
from tests._allure import dynamic_parent_suite
from tests._allure import dynamic_story
from tests._allure import dynamic_sub_suite
from tests._allure import dynamic_suite
from tests._allure import dynamic_tag
from tests._factories import adapter_context_factory as _adapter_context_factory
from tests._factories import pipeline_spec_factory as _pipeline_spec_factory
from tests._factories import run_context_factory as _run_context_factory
from tests._factories import step_spec_factory as _step_spec_factory
from tests._snapshots import Snapshot

# ============================================================================
# Helpers
# ============================================================================

pytest_plugins = ['di_effect_test.fixtures']

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIRS = [ROOT]
_REPORT_ENV = 'DI_EFFECT_TEST_REPORT'
_REPORT_DIR_ENV = 'DI_EFFECT_TEST_REPORT_DIR'
_REPORT_NAME_ENV = 'DI_EFFECT_TEST_REPORT_NAME'
_ALLURE_RESULTS_ENV = 'DI_EFFECT_ALLURE_RESULTS_DIR'
_ALLURE_REPORT_ENV = 'DI_EFFECT_ALLURE_REPORT_DIR'
_JUNIT_XML_ENV = 'DI_EFFECT_JUNIT_XML'
_COVERAGE_XML_ENV = 'DI_EFFECT_COVERAGE_XML'
_COVERAGE_JSON_ENV = 'DI_EFFECT_COVERAGE_JSON'
_REPORT_OUTCOMES = ('passed', 'failed', 'skipped', 'xfailed', 'xpassed', 'error')
_OUTCOME_PRIORITY = {
    'passed': 0,
    'xfailed': 1,
    'skipped': 2,
    'xpassed': 3,
    'failed': 4,
    'error': 5,
}
_ATTACHMENT_LIMIT = 20000
_LABEL_AUDIT_SAMPLE_LIMIT = 10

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


def _track_sqlite_connect(*args, **kwargs):
    """Internal helper for track sqlite connect."""
    conn = _SQLITE_CONNECT(*args, **kwargs)
    _SQLITE_CONNECTIONS.append(conn)
    return conn


def _install_dolphindb_stub() -> None:
    """Internal helper for install dolphindb stub."""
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


def _install_kafka_stub() -> None:
    """Internal helper for install kafka stub."""
    if importlib.util.find_spec('kafka') is not None:
        return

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


_HYPOTHESIS_DIR_ENV = 'DI_EFFECT_HYPOTHESIS_DIR'
_HYPOTHESIS_PROFILE = 'di-effect'


def _configure_hypothesis_database() -> None:
    """Internal helper for configure hypothesis database."""
    base = os.getenv(_HYPOTHESIS_DIR_ENV)
    if not base:
        base = str(ROOT / 'var' / 'cache' / 'hypothesis')
    try:
        from hypothesis import database
        from hypothesis import settings
    except ImportError:
        return
    database_cls = getattr(database, 'DirectoryBasedExampleDatabase', None)
    if database_cls is None:
        return
    path = Path(base)
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    with contextlib.suppress(AttributeError, OSError, RuntimeError, TypeError, ValueError):
        settings.register_profile(
            _HYPOTHESIS_PROFILE,
            parent=settings.default,
            database=database_cls(str(path)),
        )
    if not os.getenv('HYPOTHESIS_PROFILE'):
        try:
            settings.load_profile(_HYPOTHESIS_PROFILE)
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
            return


def _bootstrap_environment() -> None:
    """Internal helper for bootstrap environment."""
    warnings.filterwarnings(
        'once',
        category=DeprecationWarning,
        module=r'pytest_asyncio(\.|$)',
    )
    sqlite3.connect = _track_sqlite_connect
    sqlite3.dbapi2.connect = _track_sqlite_connect
    _install_dolphindb_stub()
    _install_kafka_stub()
    _configure_hypothesis_database()


def pytest_configure(config) -> None:
    _bootstrap_environment()


def pytest_addoption(parser):
    parser.addini(
        'asyncio_default_fixture_loop_scope',
        'Default event loop scope for pytest-asyncio fixtures.',
        default='function',
    )


def _truthy_env(name: str) -> bool:
    """Internal helper for truthy env."""
    raw = os.getenv(name, '')
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _missing_env_vars(names):
    """Internal helper for missing env vars."""
    missing = []
    for name in names:
        raw = os.getenv(name)
        if not raw:
            missing.append(name)
            continue
        normalized = raw.strip().lower()
        if normalized in ('0', 'false', 'no', 'off'):
            missing.append(name)
    return missing


def _missing_optional_modules(names):
    """Internal helper for missing optional modules."""
    missing = []
    for name in names:
        if importlib.util.find_spec(name) is None:
            missing.append(name)
    return missing


def _report_enabled() -> bool:
    """Internal helper for report enabled."""
    if _truthy_env(_REPORT_ENV):
        return True
    return bool(os.getenv(_REPORT_DIR_ENV) or os.getenv(_REPORT_NAME_ENV))


def _format_timestamp(ts: float) -> str:
    """Internal helper for format timestamp."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts))


def _normalize_report_name(raw: Optional[str]) -> str:
    """Normalize report name."""
    if not raw:
        return 'summary'
    name = raw.strip()
    if not name:
        return 'summary'
    if name.endswith(('.json', '.md')):
        name = Path(name).stem
    name = name.replace('\\', '_').replace('/', '_')
    return name or 'summary'


def _resolve_report_dir() -> Path:
    """Resolve report dir."""
    raw = os.getenv(_REPORT_DIR_ENV)
    if raw:
        report_dir = Path(raw)
        if not report_dir.is_absolute():
            report_dir = ROOT / report_dir
        return report_dir
    return ROOT / 'var' / 'reports' / 'tests'


def _run_git(args: List[str]) -> Optional[str]:
    """Internal helper for run git."""
    try:
        result = subprocess.run(
            ['git', *args],
            cwd=str(ROOT),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _collect_git_info() -> Dict[str, str]:
    """Internal helper for collect git info."""
    info: Dict[str, str] = {}
    branch = _run_git(['rev-parse', '--abbrev-ref', 'HEAD'])
    if branch:
        info['branch'] = branch
    commit = _run_git(['rev-parse', '--short', 'HEAD'])
    if commit:
        info['commit'] = commit
    dirty = _run_git(['status', '--porcelain'])
    if dirty is not None:
        info['dirty'] = 'true' if dirty else 'false'
    return info


def _empty_outcomes() -> Dict[str, int]:
    """Internal helper for empty outcomes."""
    return dict.fromkeys(_REPORT_OUTCOMES, 0)


def _init_label_audit() -> Dict[str, object]:
    """Internal helper for init label audit."""
    return {
        'total': 0,
        'missing_layer': 0,
        'missing_component': 0,
        'missing_module': 0,
        'missing_layer_samples': [],
        'missing_component_samples': [],
        'missing_module_samples': [],
    }


def _bump_outcome(counts: Dict[str, int], outcome: str) -> None:
    """Internal helper for bump outcome."""
    if outcome not in counts:
        counts[outcome] = 0
    counts[outcome] += 1


def _resolve_report_state(config) -> Optional[Dict[str, object]]:
    """Resolve report state."""
    if not _report_enabled():
        return None
    state = getattr(config, '_di_effect_report', None)
    if state is None:
        report_dir = _resolve_report_dir()
        report_name = _normalize_report_name(os.getenv(_REPORT_NAME_ENV))
        state = {
            'schema_version': 1,
            'status': None,
            'exit_code': None,
            'run': {},
            'collection': {'selected': 0, 'deselected': 0, 'total': 0},
            'outcomes': _empty_outcomes(),
            'by_layer': {},
            'by_component': {},
            'by_module': {},
            'label_audit': _init_label_audit(),
            'warnings': {'count': 0, 'by_category': {}},
            'artifacts': {},
            'slow_tests': [],
            '_report_base': report_dir / report_name,
            '_node_meta': {},
            '_node_outcomes': {},
            '_start_ts': None,
            '_written': False,
        }
        config._di_effect_report = state
    return state


def _resolve_item_metadata(item) -> Dict[str, Optional[str]]:
    """Resolve item metadata."""
    path = Path(str(item.fspath)).resolve()
    parts = [part.lower() for part in path.parts]
    layer_key = _resolve_layer_key(parts)
    if item.get_closest_marker('property'):
        layer_key = 'property'
    if item.get_closest_marker('benchmark'):
        layer_key = 'benchmark'
    component = _resolve_component(parts, layer_key)
    module_name = _normalize_module_name(path.stem)
    return {
        'path': str(path),
        'layer': layer_key,
        'component': component,
        'module': module_name,
    }


def _get_item_metadata(item) -> Dict[str, Optional[str]]:
    """Return item metadata."""
    meta = getattr(item, '_di_effect_meta', None)
    if meta is None:
        meta = _resolve_item_metadata(item)
        item._di_effect_meta = meta
    return meta


def _audit_item_labels(item, meta: Dict[str, Optional[str]], audit: Dict[str, object]) -> None:
    """Internal helper for audit item labels."""
    audit['total'] = int(audit.get('total', 0)) + 1
    if not meta.get('layer'):
        audit['missing_layer'] = int(audit.get('missing_layer', 0)) + 1
        _append_limited(
            audit.setdefault('missing_layer_samples', []),
            item.nodeid,
            _LABEL_AUDIT_SAMPLE_LIMIT,
        )
    if meta.get('layer') in ('unit', 'property') and not meta.get('component'):
        audit['missing_component'] = int(audit.get('missing_component', 0)) + 1
        _append_limited(
            audit.setdefault('missing_component_samples', []),
            item.nodeid,
            _LABEL_AUDIT_SAMPLE_LIMIT,
        )
    if not meta.get('module'):
        audit['missing_module'] = int(audit.get('missing_module', 0)) + 1
        _append_limited(
            audit.setdefault('missing_module_samples', []),
            item.nodeid,
            _LABEL_AUDIT_SAMPLE_LIMIT,
        )


def _attach_failure_artifacts(item, report) -> None:
    """Internal helper for attach failure artifacts."""
    meta = _get_item_metadata(item)
    attach_json('metadata', meta)

    longrepr = getattr(report, 'longreprtext', None)
    if longrepr is None:
        longrepr = str(getattr(report, 'longrepr', '') or '')
    longrepr = _truncate_attachment(longrepr)
    if longrepr:
        attach_text('traceback', longrepr)

    stdout = _truncate_attachment(getattr(report, 'capstdout', None))
    if stdout:
        attach_text('stdout', stdout)

    stderr = _truncate_attachment(getattr(report, 'capstderr', None))
    if stderr:
        attach_text('stderr', stderr)

    caplog = _truncate_attachment(getattr(report, 'caplog', None))
    if caplog:
        attach_text('log', caplog)


def _report_outcome_for(report) -> str:
    """Internal helper for report outcome for."""
    wasxfail = getattr(report, 'wasxfail', False)
    if wasxfail:
        if report.outcome == 'passed':
            return 'xpassed'
        return 'xfailed'
    return report.outcome


def _choose_outcome(current: Optional[str], candidate: str) -> str:
    """Internal helper for choose outcome."""
    if current is None:
        return candidate
    return (
        candidate
        if _OUTCOME_PRIORITY.get(candidate, 0) >= _OUTCOME_PRIORITY.get(current, 0)
        else current
    )


def _finalize_report(state: Dict[str, object], exitstatus: int) -> Dict[str, object]:
    """Internal helper for finalize report."""
    run = state.get('run', {})
    start_ts = state.get('_start_ts')
    end_ts = time.time()
    if start_ts is None:
        start_ts = end_ts
    run['end'] = _format_timestamp(end_ts)
    run['duration_s'] = round(end_ts - start_ts, 3)
    state['run'] = run

    exit_code = int(exitstatus)
    state['exit_code'] = exit_code
    status_map = {
        0: 'passed',
        1: 'failed',
        2: 'interrupted',
        3: 'error',
        4: 'usage_error',
        5: 'no_tests',
    }
    state['status'] = status_map.get(exit_code, 'error')

    node_meta: Dict[str, Dict[str, Optional[str]]] = state.get('_node_meta', {})
    node_outcomes: Dict[str, Dict[str, object]] = state.get('_node_outcomes', {})

    outcomes = _empty_outcomes()
    by_layer: Dict[str, Dict[str, int]] = {}
    by_component: Dict[str, Dict[str, int]] = {}
    by_module: Dict[str, Dict[str, int]] = {}
    slow_tests = []

    for nodeid, data in node_outcomes.items():
        outcome = data.get('outcome')
        if not outcome:
            continue
        _bump_outcome(outcomes, outcome)
        meta = node_meta.get(nodeid, {})
        layer = meta.get('layer') or 'unclassified'
        component = meta.get('component') or 'root'
        module = meta.get('module') or 'unknown'

        layer_counts = by_layer.setdefault(layer, _empty_outcomes())
        component_counts = by_component.setdefault(component, _empty_outcomes())
        module_counts = by_module.setdefault(module, _empty_outcomes())
        _bump_outcome(layer_counts, outcome)
        _bump_outcome(component_counts, outcome)
        _bump_outcome(module_counts, outcome)

        duration = data.get('duration_s')
        if duration is not None:
            slow_tests.append(
                {
                    'nodeid': nodeid,
                    'duration_s': round(float(duration), 3),
                    'layer': meta.get('layer'),
                    'component': meta.get('component'),
                    'module': meta.get('module'),
                }
            )

    slow_tests.sort(key=lambda item: item['duration_s'], reverse=True)

    state['outcomes'] = outcomes
    state['by_layer'] = by_layer
    state['by_component'] = by_component
    state['by_module'] = by_module
    state['slow_tests'] = slow_tests[:10]

    return {key: value for key, value in state.items() if not key.startswith('_')}


def _append_summary(lines: List[str], payload: Dict[str, object]) -> None:
    """Internal helper for append summary."""
    run = payload.get('run', {})
    collection = payload.get('collection', {})
    warnings_summary = payload.get('warnings', {})
    summary_items = [
        ('Status', payload.get('status')),
        ('Exit code', payload.get('exit_code')),
        ('Start', run.get('start')),
        ('End', run.get('end')),
        ('Duration (s)', run.get('duration_s')),
        ('Python', run.get('python')),
        ('Platform', run.get('platform')),
        ('Host', run.get('host')),
        ('CWD', run.get('cwd')),
        ('Selected', collection.get('selected')),
        ('Deselected', collection.get('deselected')),
        ('Total', collection.get('total')),
        ('Warnings', warnings_summary.get('count')),
    ]
    for label, value in summary_items:
        lines.append(f'- {label}: {value}')

    git = run.get('git')
    if git:
        git_items = [
            ('Git branch', git.get('branch')),
            ('Git commit', git.get('commit')),
            ('Git dirty', git.get('dirty')),
        ]
        for label, value in git_items:
            lines.append(f'- {label}: {value}')


def _append_artifacts(lines: List[str], artifacts: Dict[str, object]) -> None:
    """Internal helper for append artifacts."""
    if not artifacts:
        return
    lines.append('')
    lines.append('## Artifacts')
    artifact_items = [
        ('Allure results', artifacts.get('allure_results_dir')),
        ('Allure report', artifacts.get('allure_report_dir')),
        ('JUnit XML', artifacts.get('junit_xml')),
        ('Coverage XML', artifacts.get('coverage_xml')),
        ('Coverage JSON', artifacts.get('coverage_json')),
    ]
    for label, value in artifact_items:
        if value:
            lines.append(f'- {label}: {value}')


def _append_outcomes(lines: List[str], outcomes: Dict[str, int]) -> None:
    """Internal helper for append outcomes."""
    lines.append('')
    lines.append('## Outcomes')
    for key in _REPORT_OUTCOMES:
        lines.append(f'- {key}: {outcomes.get(key, 0)}')


def _append_group_table(
    lines: List[str],
    title: str,
    groups: Dict[str, Dict[str, int]],
    limit: int,
) -> None:
    """Internal helper for append group table."""
    if not groups:
        return
    sorted_items = sorted(
        groups.items(),
        key=lambda item: (-(sum(item[1].values())), item[0]),
    )
    trimmed = sorted_items[:limit]
    lines.append('')
    lines.append(f'## {title}')
    lines.append('| group | total | passed | failed | error | skipped | xfailed | xpassed |')
    lines.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
    for name, counts in trimmed:
        total = sum(counts.values())
        lines.append(
            f'| `{name}` | {total} | {counts.get("passed", 0)} | {counts.get("failed", 0)} | '
            f'{counts.get("error", 0)} | {counts.get("skipped", 0)} | {counts.get("xfailed", 0)} | '
            f'{counts.get("xpassed", 0)} |'
        )
    if len(sorted_items) > limit:
        lines.append(f'- Note: showing top {limit} groups by total tests.')


def _append_label_audit(lines: List[str], label_audit: Dict[str, object]) -> None:
    """Internal helper for append label audit."""
    if not label_audit:
        return
    lines.append('')
    lines.append('## Classification Audit')
    lines.append('| issue | count | samples |')
    lines.append('| --- | ---: | --- |')

    def _samples_for(key: str) -> str:
        samples = label_audit.get(key, [])
        if not samples:
            return '-'
        formatted = []
        for sample in samples:
            escaped = str(sample).replace('|', '\\|')
            formatted.append(f'`{escaped}`')
        return ', '.join(formatted)

    lines.append(f'| total tests | {label_audit.get("total", 0)} | - |')
    lines.append(
        f'| missing layer | {label_audit.get("missing_layer", 0)} | '
        f'{_samples_for("missing_layer_samples")} |'
    )
    lines.append(
        f'| missing component (unit/property) | {label_audit.get("missing_component", 0)} | '
        f'{_samples_for("missing_component_samples")} |'
    )
    lines.append(
        f'| missing module | {label_audit.get("missing_module", 0)} | '
        f'{_samples_for("missing_module_samples")} |'
    )


def _append_slow_tests(lines: List[str], slow_tests: List[Dict[str, object]]) -> None:
    """Internal helper for append slow tests."""
    if not slow_tests:
        return
    lines.append('')
    lines.append('## Slow Tests (Top 10)')
    lines.append('| rank | duration_s | nodeid |')
    lines.append('| ---: | ---: | --- |')
    for idx, item in enumerate(slow_tests, 1):
        nodeid = str(item.get('nodeid') or '').replace('|', '\\|')
        duration = item.get('duration_s')
        lines.append(f'| {idx} | {duration} | `{nodeid}` |')


def _render_report_markdown(payload: Dict[str, object]) -> str:
    """Internal helper for render report markdown."""
    lines = ['# Test Summary', '']
    _append_summary(lines, payload)
    _append_artifacts(lines, payload.get('artifacts', {}))
    _append_outcomes(lines, payload.get('outcomes', {}))
    _append_group_table(lines, 'By Layer', payload.get('by_layer', {}), 20)
    _append_group_table(lines, 'By Component', payload.get('by_component', {}), 25)
    _append_group_table(lines, 'By Module', payload.get('by_module', {}), 30)
    _append_label_audit(lines, payload.get('label_audit', {}))
    _append_slow_tests(lines, payload.get('slow_tests', []))
    lines.append('')
    return '\n'.join(lines)


def _marker_values(marker, kw_key: str) -> List[str]:
    """Internal helper for marker values."""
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


def _append_limited(target: List[str], value: str, limit: int) -> None:
    """Internal helper for append limited."""
    if len(target) >= limit:
        return
    target.append(value)


def _truncate_attachment(text: Optional[str], limit: int = _ATTACHMENT_LIMIT) -> Optional[str]:
    """Internal helper for truncate attachment."""
    if not text:
        return None
    if len(text) <= limit:
        return text
    return text[:limit] + '\n...[truncated]'


def _has_allure_label(item, label_type: str) -> bool:
    """Return whether allure label."""
    for marker in item.iter_markers(name='allure_label'):
        if marker.kwargs.get('label_type') == label_type and marker.args:
            return True
    return False


def _normalize_module_name(stem: str) -> str:
    """Normalize module name."""
    if stem.startswith('test_'):
        return stem[5:]
    return stem


def _resolve_layer_key(parts):
    """Resolve layer key."""
    for key in ('unit', 'integration', 'e2e', 'property', 'benchmark', 'benchmarks'):
        if key in parts:
            return key
    return None


def _resolve_component(parts, layer_key):
    """Resolve component."""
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


def _is_e2e_item(item) -> bool:
    """Return whether e2e item."""
    if item.get_closest_marker('e2e'):
        return True
    path = Path(str(item.fspath)).resolve()
    parts = [part.lower() for part in path.parts]
    return _resolve_layer_key(parts) == 'e2e'


def _should_deselect_item(item, *, enable_property: bool, enable_legacy: bool) -> bool:
    """Return whether deselect item."""
    path = Path(str(item.fspath)).resolve()
    parts = [part.lower() for part in path.parts]
    layer_key = _resolve_layer_key(parts)
    if _is_e2e_item(item) and not _truthy_env('DI_EFFECT_IT_REAL'):
        return True
    if not enable_property and (item.get_closest_marker('property') or layer_key == 'property'):
        return True
    if not enable_legacy and item.get_closest_marker('legacy'):
        return True
    requires_env = item.get_closest_marker('requires_env')
    if requires_env:
        required = _marker_values(requires_env, 'names')
        if _missing_env_vars(required):
            return True
    requires_optional = item.get_closest_marker('requires_optional')
    if requires_optional:
        required = _marker_values(requires_optional, 'modules')
        if _missing_optional_modules(required):
            return True
    return False


def _update_collection_state(state, items, deselected) -> None:
    """Internal helper for update collection state."""
    if state is None:
        return
    collection = state['collection']
    collection['selected'] = len(items)
    collection['deselected'] = len(deselected)
    collection['total'] = collection['selected'] + collection['deselected']
    node_meta = state.get('_node_meta', {})
    label_audit = _init_label_audit()
    for item in items:
        meta = _get_item_metadata(item)
        node_meta[item.nodeid] = meta
        _audit_item_labels(item, meta, label_audit)
    state['_node_meta'] = node_meta
    state['label_audit'] = label_audit


def _apply_layer_markers(items) -> None:
    """Apply layer markers."""
    for item in items:
        path = Path(str(item.fspath)).resolve()
        parts = [part.lower() for part in path.parts]
        if 'tests' in parts and 'unit' in parts:
            item.add_marker('unit')
        if 'tests' in parts and 'integration' in parts:
            item.add_marker('integration')
        if 'tests' in parts and 'e2e' in parts:
            item.add_marker('e2e')
        if 'tests' in parts and 'property' in parts:
            item.add_marker('property')
        if 'tests' in parts and ('benchmark' in parts or 'benchmarks' in parts):
            item.add_marker('benchmark')


def pytest_collection_modifyitems(config, items):
    state = _resolve_report_state(config)
    enable_property = _truthy_env('DI_EFFECT_PROPERTY_TESTS')
    enable_legacy = _truthy_env('DI_EFFECT_LEGACY_TESTS')
    deselected = []
    selected = []
    for item in items:
        if _should_deselect_item(
            item, enable_property=enable_property, enable_legacy=enable_legacy
        ):
            deselected.append(item)
        else:
            selected.append(item)
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected

    _update_collection_state(state, items, deselected)
    _apply_layer_markers(items)


def pytest_runtest_setup(item):
    meta = _get_item_metadata(item)
    layer_key = meta.get('layer')
    if not layer_key:
        return
    layer = 'E2E' if layer_key == 'e2e' else layer_key.capitalize()
    component = meta.get('component')
    module_name = meta.get('module')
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


def pytest_sessionstart(session):
    state = _resolve_report_state(session.config)
    if state is None:
        return
    if state.get('_start_ts') is not None:
        return
    start_ts = time.time()
    state['_start_ts'] = start_ts
    run = {
        'start': _format_timestamp(start_ts),
        'python': sys.version.split()[0],
        'platform': platform.platform(),
        'host': platform.node(),
        'cwd': str(ROOT),
        'pid': os.getpid(),
        'ci': 'true' if os.getenv('CI') else 'false',
    }
    git_info = _collect_git_info()
    if git_info:
        run['git'] = git_info
    state['run'] = run

    artifacts = {}
    allure_results = os.getenv(_ALLURE_RESULTS_ENV)
    if allure_results:
        artifacts['allure_results_dir'] = allure_results
    allure_report = os.getenv(_ALLURE_REPORT_ENV)
    if allure_report:
        artifacts['allure_report_dir'] = allure_report
    junit_xml = os.getenv(_JUNIT_XML_ENV)
    if junit_xml:
        artifacts['junit_xml'] = junit_xml
    coverage_xml = os.getenv(_COVERAGE_XML_ENV)
    if coverage_xml:
        artifacts['coverage_xml'] = coverage_xml
    coverage_json = os.getenv(_COVERAGE_JSON_ENV)
    if coverage_json:
        artifacts['coverage_json'] = coverage_json
    state['artifacts'] = artifacts


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    state = _resolve_report_state(item.config)
    if state is None:
        return
    node_outcomes = state.get('_node_outcomes', {})
    node_state = node_outcomes.setdefault(report.nodeid, {'outcome': None, 'duration_s': None})

    if report.when == 'call':
        outcome_label = _report_outcome_for(report)
        node_state['outcome'] = _choose_outcome(node_state.get('outcome'), outcome_label)
        node_state['duration_s'] = report.duration
    elif report.when == 'setup':
        if report.outcome == 'failed':
            node_state['outcome'] = _choose_outcome(node_state.get('outcome'), 'error')
        elif report.outcome == 'skipped':
            outcome_label = _report_outcome_for(report)
            node_state['outcome'] = _choose_outcome(node_state.get('outcome'), outcome_label)
    elif report.when == 'teardown' and report.outcome == 'failed':
        node_state['outcome'] = _choose_outcome(node_state.get('outcome'), 'error')

    node_outcomes[report.nodeid] = node_state
    state['_node_outcomes'] = node_outcomes

    if report.outcome == 'failed' and not getattr(report, 'wasxfail', False):
        _attach_failure_artifacts(item, report)


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    state = _resolve_report_state(config)
    if state is None or state.get('_written'):
        return
    warnings_list = terminalreporter.stats.get('warnings', [])
    warning_state = state.get('warnings', {'count': 0, 'by_category': {}})
    warning_state['count'] = len(warnings_list)
    category_counts = warning_state.get('by_category', {})
    for warning in warnings_list:
        category = getattr(warning, 'category', None)
        if category is None:
            message = getattr(warning, 'message', None)
            category = getattr(message, 'category', None) if message else None
        name = category.__name__ if category else 'Warning'
        category_counts[name] = category_counts.get(name, 0) + 1
    warning_state['by_category'] = category_counts
    state['warnings'] = warning_state

    payload = _finalize_report(state, exitstatus)
    report_base = state.get('_report_base')
    if report_base:
        report_base.parent.mkdir(parents=True, exist_ok=True)
        json_path = Path(str(report_base) + '.json')
        md_path = Path(str(report_base) + '.md')
        json_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
        md_path.write_text(_render_report_markdown(payload), encoding='utf-8')
    state['_written'] = True


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    state = _resolve_report_state(session.config)
    if state is None or state.get('_written'):
        return
    if session.config.pluginmanager.getplugin('terminalreporter'):
        return
    payload = _finalize_report(state, exitstatus)
    report_base = state.get('_report_base')
    if report_base:
        report_base.parent.mkdir(parents=True, exist_ok=True)
        json_path = Path(str(report_base) + '.json')
        md_path = Path(str(report_base) + '.md')
        json_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
        md_path.write_text(_render_report_markdown(payload), encoding='utf-8')
    state['_written'] = True


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    for conn in _SQLITE_CONNECTIONS:
        try:
            conn.close()
        except (AttributeError, sqlite3.Error, RuntimeError, TypeError, ValueError):
            continue
    _SQLITE_CONNECTIONS[:] = []


@pytest.fixture
def temp_path(tmp_path):
    return tmp_path


@pytest.fixture
def run_context_factory():
    return _run_context_factory


@pytest.fixture
def adapter_context_factory():
    return _adapter_context_factory


@pytest.fixture
def step_spec_factory():
    return _step_spec_factory


@pytest.fixture
def pipeline_spec_factory():
    return _pipeline_spec_factory


@pytest.fixture
def snapshot(request):
    return Snapshot(request).assert_match
