"""Tests for CLI policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.metadata.smoke_cache as smoke_cache
import di_effect_tooling.repo.policy.runtime.preflight.cli as module
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import preflight_cache_env
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import (
    write_preflight_cache_hit,
)

# ============================================================================
# Tests
# ============================================================================


def test_cli_smoke_preflight_cache_hit_requires_cached_entries(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / 'demo.py'
    source.write_text('value = 1\n', encoding='utf-8')
    entry = CliEntry('di-effect demo', 'Demo command.', 'demo.py')
    fingerprint = smoke_cache.entry_fingerprint(entry, tmp_path)
    cache_path = tmp_path / 'cli_smoke.json'
    write_preflight_cache_hit(
        cache_path,
        version=smoke_cache.CACHE_VERSION,
        key=smoke_cache.cache_entry_key(entry),
        fingerprint=fingerprint,
        entry_extra={'timestamp': 1},
    )
    monkeypatch.setattr(module, 'build_cli_inventory', lambda _root: [entry])

    assert module.cli_smoke_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'repo', 'check', 'cli', 'smoke']},
        preflight_cache_env(
            cache_path,
            enabled_env=smoke_cache.CACHE_ENV,
            path_env=smoke_cache.CACHE_PATH_ENV,
        ),
    )


def test_cli_smoke_preflight_cache_miss_for_uncached_entry(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / 'demo.py'
    source.write_text('value = 1\n', encoding='utf-8')
    entry = CliEntry('di-effect demo', 'Demo command.', 'demo.py')
    monkeypatch.setattr(module, 'build_cli_inventory', lambda _root: [entry])

    assert not module.cli_smoke_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'repo', 'check', 'cli', 'smoke']},
        {smoke_cache.CACHE_ENV: '1'},
    )


def test_cli_smoke_preflight_cache_hit_filters_command_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / 'demo.py'
    source.write_text('value = 1\n', encoding='utf-8')
    other_source = tmp_path / 'other.py'
    other_source.write_text('value = 2\n', encoding='utf-8')
    entry = CliEntry('di-effect demo', 'Demo command.', 'demo.py')
    other_entry = CliEntry('di-effect other', 'Other command.', 'other.py')
    cache_path = tmp_path / 'cli_smoke.json'
    write_preflight_cache_hit(
        cache_path,
        version=smoke_cache.CACHE_VERSION,
        key=smoke_cache.cache_entry_key(entry),
        fingerprint=smoke_cache.entry_fingerprint(entry, tmp_path),
        entry_extra={'timestamp': 1},
    )
    monkeypatch.setattr(module, 'build_cli_inventory', lambda _root: [entry, other_entry])

    assert module.cli_smoke_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'cli',
                'smoke',
                '--cache',
                '--cache-path',
                str(cache_path),
                '--jobs',
                '2',
                'demo.py',
            ]
        },
        {},
    )
