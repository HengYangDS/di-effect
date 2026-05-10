"""Tests for fingerprint-backed check-result reporting adapters."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.result.cache as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_fingerprint_check_skips_usable_cache_hit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The public runner owns cache-hit short-circuiting."""
    state = TestNamespace(path=tmp_path / 'cache.json', entries={}, fingerprint='abc', hit=True)
    calls = []

    monkeypatch.setattr(module, 'resolve_fingerprint_cache_state', lambda **_kwargs: state)

    exit_code = module.run_fingerprint_check(
        title='Demo',
        root=tmp_path,
        cache_env='DEMO_CACHE',
        cache_path_env='DEMO_CACHE_PATH',
        default_path=tmp_path / 'cache.json',
        cache_version=1,
        cache_key='demo',
        fingerprint_provider=lambda: 'abc',
        run_check=lambda _cache_state: calls.append('run') or 7,
        emit_skip=lambda title, *, reason: calls.append(('skip', title, reason)),
        save_fingerprint=lambda **kwargs: calls.append(('save', kwargs)),
    )

    assert exit_code == 0
    assert calls == [('skip', 'Demo', 'cache hit')]


def test_fingerprint_issue_check_cache_builds_from_surface_contract(tmp_path: Path) -> None:
    """Cache declarations should not duplicate surface-owned env/path constants."""
    surface = TestNamespace(
        CACHE_ENV='DEMO_CACHE',
        CACHE_PATH_ENV='DEMO_CACHE_PATH',
        DEFAULT_CACHE_PATH=Path('var/cache/demo.json'),
        CACHE_VERSION=3,
        CACHE_KEY='demo',
    )

    cache = module.fingerprint_issue_check_cache(
        surface,
        fingerprint_provider=lambda root: root.name,
        repo_state_provider=lambda root: {'root': root.name},
    )

    assert cache.cache_env == 'DEMO_CACHE'
    assert cache.cache_path_env == 'DEMO_CACHE_PATH'
    assert cache.default_path == Path('var/cache/demo.json')
    assert cache.version == 3
    assert cache.key == 'demo'
    assert cache.fingerprint_provider(tmp_path) == tmp_path.name
    assert cache.save_extra_provider is not None
    assert cache.save_extra_provider(tmp_path) == {'repo_state': {'root': tmp_path.name}}


def test_scoped_fingerprint_issue_check_cache_suppresses_repo_state_for_scoped_runs(
    tmp_path: Path,
) -> None:
    """Changed or explicit scopes should not persist full-scope repo-state metadata."""
    surface = TestNamespace(
        CACHE_ENV='DEMO_CACHE',
        CACHE_PATH_ENV='DEMO_CACHE_PATH',
        DEFAULT_CACHE_PATH=Path('var/cache/demo.json'),
        CACHE_VERSION=1,
        CACHE_KEY='demo',
    )
    calls = []

    cache = module.scoped_fingerprint_issue_check_cache(
        TestNamespace(paths=('pkg/demo.py',), changed_only=True, base='base', head='head'),
        surface,
        fingerprint_provider=lambda root, **kwargs: calls.append((root, kwargs)) or 'abc',
        repo_state_provider=lambda _root: {'full': True},
    )

    assert cache.fingerprint_provider(tmp_path) == 'abc'
    assert calls == [
        (
            tmp_path,
            {
                'explicit_paths': ('pkg/demo.py',),
                'changed_only': True,
                'base': 'base',
                'head': 'head',
            },
        )
    ]
    assert cache.save_extra_provider is not None
    assert cache.save_extra_provider(tmp_path) is None


def test_run_fingerprint_check_can_reject_unusable_cache_hit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A cache hit can fall through when a materialized side effect is missing."""
    state = TestNamespace(path=tmp_path / 'cache.json', entries={}, fingerprint='abc', hit=True)
    saved = []

    monkeypatch.setattr(module, 'resolve_fingerprint_cache_state', lambda **_kwargs: state)

    exit_code = module.run_fingerprint_check(
        title='Demo',
        root=tmp_path,
        cache_env='DEMO_CACHE',
        cache_path_env='DEMO_CACHE_PATH',
        default_path=tmp_path / 'cache.json',
        cache_version=1,
        cache_key='demo',
        fingerprint_provider=lambda: 'abc',
        run_check=lambda cache_state: 0 if cache_state is state else 9,
        cache_hit_predicate=lambda _cache_state: False,
        save_fingerprint=lambda **kwargs: saved.append(kwargs),
    )

    assert exit_code == 0
    assert saved == [
        {
            'path': tmp_path / 'cache.json',
            'entries': {},
            'key': 'demo',
            'fingerprint': 'abc',
            'version': 1,
        }
    ]


def test_run_fingerprint_check_can_suppress_success_save(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A successful miss can opt out of persistence when side findings remain."""
    state = TestNamespace(path=tmp_path / 'cache.json', entries={}, fingerprint='abc', hit=False)
    saved = []

    monkeypatch.setattr(module, 'resolve_fingerprint_cache_state', lambda **_kwargs: state)

    exit_code = module.run_fingerprint_check(
        title='Demo',
        root=tmp_path,
        cache_env='DEMO_CACHE',
        cache_path_env='DEMO_CACHE_PATH',
        default_path=tmp_path / 'cache.json',
        cache_version=1,
        cache_key='demo',
        fingerprint_provider=lambda: 'abc',
        run_check=lambda _cache_state: 0,
        save_predicate=lambda _cache_state: False,
        save_fingerprint=lambda **kwargs: saved.append(kwargs),
    )

    assert exit_code == 0
    assert saved == []


def test_run_fingerprint_check_persists_declared_extra_metadata(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The cache-result owner persists side-effect fingerprints without local lifecycle copies."""
    state = TestNamespace(path=tmp_path / 'cache.json', entries={}, fingerprint='abc', hit=False)
    saved = []

    monkeypatch.setattr(module, 'resolve_fingerprint_cache_state', lambda **_kwargs: state)

    exit_code = module.run_fingerprint_check(
        title='Demo',
        root=tmp_path,
        cache_env='DEMO_CACHE',
        cache_path_env='DEMO_CACHE_PATH',
        default_path=tmp_path / 'cache.json',
        cache_version=1,
        cache_key='demo',
        fingerprint_provider=lambda: 'abc',
        run_check=lambda _cache_state: 0,
        save_extra_provider=lambda cache_state: {'outputs': str(cache_state.path)},
        save_fingerprint=lambda **kwargs: saved.append(kwargs),
    )

    assert exit_code == 0
    assert saved == [
        {
            'path': tmp_path / 'cache.json',
            'entries': {},
            'key': 'demo',
            'fingerprint': 'abc',
            'version': 1,
            'extra': {'outputs': str(tmp_path / 'cache.json')},
        }
    ]


def test_run_fingerprint_issue_check_emits_failure_with_rows(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The issue runner owns miss reporting and avoids saving failed results."""
    state = TestNamespace(path=tmp_path / 'cache.json', entries={}, fingerprint='abc', hit=False)
    emitted = []
    saved = []

    monkeypatch.setattr(module, 'resolve_fingerprint_cache_state', lambda **_kwargs: state)
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.run_fingerprint_issue_check(
        title='Demo',
        root=tmp_path,
        cache_env='DEMO_CACHE',
        cache_path_env='DEMO_CACHE_PATH',
        default_path=tmp_path / 'cache.json',
        cache_version=3,
        cache_key='demo',
        fingerprint_provider=lambda: 'abc',
        collect_issues=lambda: ('demo.py:1: issue',),
        rows_provider=lambda cache_state: [('Cache enabled', cache_state.path is not None)],
        hint='fix it',
        save_fingerprint=lambda **kwargs: saved.append(kwargs),
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Demo',
            {
                'rows': [('Cache enabled', True)],
                'issues': ('demo.py:1: issue',),
                'hint': 'fix it',
                'issue_title': 'Issues',
            },
        )
    ]
    assert saved == []
