"""Tests for quality policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.strict.cache as strict_audit_cache
import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as json_rendering
import di_effect_tooling.repo.policy.runtime.preflight.quality.checks as module
from tests._json import write_json_mapping_file
from tests._policy_preflight_cache_fixtures import fail_if_called
from tests._policy_preflight_cache_fixtures import preflight_cache_env
from tests._policy_preflight_cache_fixtures import write_preflight_cache_hit

# ============================================================================
# Tests
# ============================================================================


def test_strict_audits_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff'])
    _write_json_report(tmp_path, 'var/reports/quality/strict-ruff.json')
    write_preflight_cache_hit(
        cache_path,
        version=strict_audit_cache.CACHE_VERSION,
        key=cache_key,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )

    assert module.strict_audits_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'strict-audits',
                '--mode',
                'ruff',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=strict_audit_cache.CACHE_ENV,
            path_env=strict_audit_cache.CACHE_PATH_ENV,
        ),
    )


def test_strict_audits_preflight_repo_state_hit_avoids_full_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo_state = {'head': 'abc', 'dirty': 'def', 'runtime': 'ghi'}
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff'])
    _write_json_report(tmp_path, 'var/reports/quality/strict-ruff.json')
    write_preflight_cache_hit(
        cache_path,
        version=strict_audit_cache.CACHE_VERSION,
        key=cache_key,
        entry_extra={'repo_state': repo_state},
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'compute_repo_state',
        lambda *_args, **_kwargs: repo_state,
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'compute_fingerprint',
        fail_if_called('strict audit fingerprint should not run on repo-state hit'),
    )

    assert module.strict_audits_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'strict-audits',
                '--mode',
                'ruff',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=strict_audit_cache.CACHE_ENV,
            path_env=strict_audit_cache.CACHE_PATH_ENV,
        ),
    )


def test_strict_audits_preflight_cache_hit_when_each_mode_is_cached(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    _write_json_report(tmp_path, 'var/reports/quality/strict-ruff.json')
    _write_json_report(tmp_path, 'var/reports/quality/ruff-advisory.json')
    _write_json_report(tmp_path, 'var/reports/quality/ruff-advisory-summary.json')
    _write_json_report(tmp_path, 'var/reports/quality/ruff-ignored-advisory.json')
    _write_json_report(tmp_path, 'var/reports/quality/ruff-ignored-advisory-summary.json')
    write_json_mapping_file(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {
                strict_audit_cache.cache_key([mode]): {'fingerprint': mode}
                for mode in module.QUALITY_STRICT_AUDIT_MODES
            },
        },
        ensure_parent=True,
    )

    def _fingerprint(_root: Path, *, modes: list, **_kwargs: object) -> str:
        return ','.join(modes)

    monkeypatch.setattr(strict_audit_cache, 'compute_fingerprint', _fingerprint)

    assert module.strict_audits_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'repo', 'check', 'quality', 'strict-audits']},
        preflight_cache_env(
            cache_path,
            enabled_env=strict_audit_cache.CACHE_ENV,
            path_env=strict_audit_cache.CACHE_PATH_ENV,
        ),
    )


def test_strict_audits_preflight_uses_shared_default_cache_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary_root = tmp_path / 'primary'
    worktree_root = tmp_path / 'worktree'
    primary_root.mkdir()
    worktree_root.mkdir()
    cache_path = primary_root / strict_audit_cache.DEFAULT_CACHE_PATH
    cache_key = strict_audit_cache.cache_key(['ruff'])
    _write_json_report(worktree_root, 'var/reports/quality/strict-ruff.json')
    write_preflight_cache_hit(
        cache_path,
        version=strict_audit_cache.CACHE_VERSION,
        key=cache_key,
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'resolve_primary_checkout_root',
        lambda _root: primary_root,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )

    assert module.strict_audits_preflight_cache_hit(
        worktree_root,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'strict-audits',
                '--mode',
                'ruff',
            ],
        },
        {strict_audit_cache.CACHE_ENV: '1'},
    )


def test_strict_audits_preflight_cache_miss_when_report_artifact_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff-advisory'])
    write_preflight_cache_hit(
        cache_path,
        version=strict_audit_cache.CACHE_VERSION,
        key=cache_key,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )

    assert not module.strict_audits_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'strict-audits',
                '--mode',
                'ruff-advisory',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=strict_audit_cache.CACHE_ENV,
            path_env=strict_audit_cache.CACHE_PATH_ENV,
        ),
    )


def test_strict_audits_preflight_cache_miss_when_ruff_advisory_summary_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff-advisory'])
    _write_json_report(tmp_path, 'var/reports/quality/ruff-advisory.json')
    write_preflight_cache_hit(
        cache_path,
        version=strict_audit_cache.CACHE_VERSION,
        key=cache_key,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )

    assert not module.strict_audits_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'strict-audits',
                '--mode',
                'ruff-advisory',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=strict_audit_cache.CACHE_ENV,
            path_env=strict_audit_cache.CACHE_PATH_ENV,
        ),
    )


def test_strict_audits_preflight_cache_miss_when_disabled(tmp_path: Path) -> None:
    assert not module.strict_audits_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'repo', 'check', 'quality', 'strict-audits']},
        {},
    )


def _write_json_report(root: Path, rel_path: str) -> None:
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('[]\n', encoding='utf-8')


def test_json_rendering_preflight_repo_state_hit_avoids_full_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo_state = {'head': 'abc', 'dirty': 'def'}
    cache_path = tmp_path / 'json_rendering.json'
    write_preflight_cache_hit(
        cache_path,
        version=json_rendering.CACHE_VERSION,
        key=json_rendering.CACHE_KEY,
        entry_extra={'repo_state': repo_state},
    )
    monkeypatch.setattr(
        json_rendering,
        'compute_json_rendering_repo_state',
        lambda _root, env=None: repo_state,
    )
    monkeypatch.setattr(
        json_rendering,
        'compute_json_rendering_fingerprint',
        fail_if_called('JSON-rendering fingerprint should not run on repo-state hit'),
    )

    assert module.json_rendering_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'repo', 'check', 'quality', 'json-rendering']},
        preflight_cache_env(
            cache_path,
            enabled_env=json_rendering.CACHE_ENV,
            path_env=json_rendering.CACHE_PATH_ENV,
        ),
    )
