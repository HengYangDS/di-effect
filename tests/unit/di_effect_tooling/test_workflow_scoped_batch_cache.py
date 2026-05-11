"""Tests for di_effect_tooling.workflow.caching.scoped_batch_cache."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.workflow.caching.scoped_batch_cache as scoped_batch_cache
from tests._json import load_json_mapping_file
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_all_batches_cached_defaults_to_whole_target_fallback(tmp_path: Path) -> None:
    config = tmp_path / 'pyproject.toml'
    package_target = 'packages/demo/src/di_effect_demo/api.py'
    script_target = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/quality/demo.py'
    )
    package_file = tmp_path / package_target
    script_file = tmp_path / script_target

    write_toml_text_file(config, '[tool.demo]\n')
    package_file.parent.mkdir(parents=True, exist_ok=True)
    script_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    script_file.write_text('VALUE = 2\n', encoding='utf-8')

    targets = [package_target, script_target]
    fallback_fingerprint = scoped_batch_cache.compute_file_fingerprint(
        tmp_path,
        targets,
        static_paths=[config],
    )
    cache_entries = {
        scoped_batch_cache.compute_target_cache_key(targets): {'fingerprint': fallback_fingerprint}
    }

    cached = scoped_batch_cache.all_batches_cached(
        targets,
        cache_entries,
        batch_builder=lambda items: [[items[0]], [items[1]]],
        fingerprint_for_targets=lambda items: scoped_batch_cache.compute_file_fingerprint(
            tmp_path,
            items,
            static_paths=[config],
        ),
    )

    assert cached is True


def test_resolve_missing_batches_returns_only_uncached_batches(tmp_path: Path) -> None:
    config = tmp_path / 'pyproject.toml'
    first_target = 'packages/demo/src/di_effect_demo/api.py'
    second_target = (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/quality/demo.py'
    )
    first_file = tmp_path / first_target
    second_file = tmp_path / second_target

    write_toml_text_file(config, '[tool.demo]\n')
    first_file.parent.mkdir(parents=True, exist_ok=True)
    second_file.parent.mkdir(parents=True, exist_ok=True)
    first_file.write_text('VALUE = 1\n', encoding='utf-8')
    second_file.write_text('VALUE = 2\n', encoding='utf-8')

    first_fingerprint = scoped_batch_cache.compute_file_fingerprint(
        tmp_path,
        [first_target],
        static_paths=[config],
    )
    cache_entries = {
        scoped_batch_cache.compute_target_cache_key([first_target]): {
            'fingerprint': first_fingerprint
        }
    }

    missing_batches, fingerprints = scoped_batch_cache.resolve_missing_batches(
        [[first_target], [second_target]],
        cache_entries,
        fingerprint_for_targets=lambda items: scoped_batch_cache.compute_file_fingerprint(
            tmp_path,
            items,
            static_paths=[config],
        ),
    )

    assert missing_batches == [[second_target]]
    assert (
        fingerprints[scoped_batch_cache.compute_target_cache_key([first_target])]
        == first_fingerprint
    )
    assert scoped_batch_cache.compute_target_cache_key([second_target]) in fingerprints


def test_run_cached_batches_runs_only_missing_and_saves_success(tmp_path: Path) -> None:
    config = tmp_path / 'pyproject.toml'
    first_target = 'packages/demo/src/di_effect_demo/api.py'
    second_target = 'packages/extra/src/di_effect_extra/api.py'
    executed = []
    saved = []

    write_toml_text_file(config, '[tool.demo]\n')
    for target, value in ((first_target, '1'), (second_target, '2')):
        path = tmp_path / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'VALUE = {value}\n', encoding='utf-8')

    first_fingerprint = scoped_batch_cache.compute_file_fingerprint(
        tmp_path,
        [first_target],
        static_paths=[config],
    )
    cache_entries = {
        scoped_batch_cache.compute_target_cache_key([first_target]): {
            'fingerprint': first_fingerprint
        }
    }

    result = scoped_batch_cache.run_cached_batches(
        targets=[first_target, second_target],
        cache_entries=cache_entries,
        batch_builder=lambda items: [[item] for item in items],
        fingerprint_for_targets=lambda items: scoped_batch_cache.compute_file_fingerprint(
            tmp_path,
            items,
            static_paths=[config],
        ),
        run_batches=lambda batches: executed.append([list(batch) for batch in batches]) or 0,
        save_batches=lambda batches, fingerprints: saved.append(
            ([list(batch) for batch in batches], dict(fingerprints))
        ),
        emit_cache_hit=lambda: executed.append('hit'),
    )

    assert result == 0
    assert executed == [[[second_target]]]
    assert saved[0][0] == [[second_target]]
    assert scoped_batch_cache.compute_target_cache_key([first_target]) in saved[0][1]
    assert scoped_batch_cache.compute_target_cache_key([second_target]) in saved[0][1]


def test_run_cached_batches_uses_whole_target_fallback(tmp_path: Path) -> None:
    config = tmp_path / 'pyproject.toml'
    targets = [
        'packages/demo/src/di_effect_demo/api.py',
        'packages/extra/src/di_effect_extra/api.py',
    ]
    events = []

    write_toml_text_file(config, '[tool.demo]\n')
    for target in targets:
        path = tmp_path / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('VALUE = 1\n', encoding='utf-8')

    cache_entries = {
        scoped_batch_cache.compute_target_cache_key(targets): {
            'fingerprint': scoped_batch_cache.compute_file_fingerprint(
                tmp_path,
                targets,
                static_paths=[config],
            )
        }
    }

    result = scoped_batch_cache.run_cached_batches(
        targets=targets,
        cache_entries=cache_entries,
        batch_builder=lambda items: [[item] for item in items],
        fingerprint_for_targets=lambda items: scoped_batch_cache.compute_file_fingerprint(
            tmp_path,
            items,
            static_paths=[config],
        ),
        run_batches=lambda _batches: (_ for _ in ()).throw(AssertionError('cache hit expected')),
        save_batches=lambda _batches, _fingerprints: events.append('save'),
        emit_cache_hit=lambda: events.append('hit'),
    )

    assert result == 0
    assert events == ['hit']


def test_run_scoped_batch_cache_if_possible_runs_lifecycle_and_saves(tmp_path: Path) -> None:
    target = 'pkg/module.py'
    target_path = tmp_path / target
    target_path.parent.mkdir(parents=True)
    target_path.write_text('VALUE = 1\n', encoding='utf-8')
    cache_path = tmp_path / 'var/cache/demo.json'
    events = []
    monkeypatch_env_name = 'DI_EFFECT_TEST_SCOPED_BATCH_CACHE'

    result = scoped_batch_cache.run_scoped_batch_cache_if_possible(
        root=tmp_path,
        targets=[target],
        spec=scoped_batch_cache.ScopedBatchCacheSpec(
            monkeypatch_env_name,
            'DI_EFFECT_TEST_SCOPED_BATCH_CACHE_PATH',
            Path('var/cache/demo.json'),
            3,
            frozenset(('.py',)),
        ),
        batch_builder=lambda items: [list(items)],
        fingerprint_for_targets=lambda _items: 'fingerprint',
        run_batches=lambda batches: events.append([list(batch) for batch in batches]) or 0,
        emit_cache_hit=lambda: events.append('hit'),
        cache_enabled_value=True,
    )

    assert result == 0
    assert events == [[[target]]]
    assert load_json_mapping_file(cache_path) == {
        'version': 3,
        'entries': {target: {'fingerprint': 'fingerprint'}},
    }


def test_run_scoped_batch_cache_if_possible_returns_none_when_disabled(tmp_path: Path) -> None:
    result = scoped_batch_cache.run_scoped_batch_cache_if_possible(
        root=tmp_path,
        targets=['pkg/module.py'],
        spec=scoped_batch_cache.ScopedBatchCacheSpec(
            'DI_EFFECT_TEST_DISABLED_CACHE',
            'DI_EFFECT_TEST_DISABLED_CACHE_PATH',
            Path('var/cache/demo.json'),
            1,
            frozenset(('.py',)),
        ),
        batch_builder=lambda items: [list(items)],
        fingerprint_for_targets=lambda _items: 'fingerprint',
        run_batches=lambda _batches: (_ for _ in ()).throw(AssertionError('disabled cache ran')),
        emit_cache_hit=lambda: None,
    )

    assert result is None


def test_update_batch_cache_entries_persists_only_batches_with_fingerprints(tmp_path: Path) -> None:
    cache_path = tmp_path / 'cache.json'
    entries = {}
    saved = []
    target = 'packages/demo/src/di_effect_demo/api.py'

    scoped_batch_cache.update_batch_cache_entries(
        path=cache_path,
        entries=entries,
        version=7,
        batches=[
            [target],
            [
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/quality/demo.py'
            ],
        ],
        fingerprints={
            scoped_batch_cache.compute_target_cache_key([target]): 'abc123',
        },
        save_entries=lambda **kwargs: saved.append(kwargs),
    )

    assert entries == {
        scoped_batch_cache.compute_target_cache_key([target]): {'fingerprint': 'abc123'}
    }
    assert saved == [{'path': cache_path, 'entries': entries, 'version': 7}]


def test_can_cache_file_targets_accepts_existing_files_with_suffix_filter(tmp_path: Path) -> None:
    target = tmp_path / 'pkg' / 'module.py'
    target.parent.mkdir(parents=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')

    assert scoped_batch_cache.can_cache_file_targets(
        tmp_path,
        ['pkg/module.py'],
        suffixes={'.py', '.pyi'},
    )


def test_can_cache_file_targets_accepts_extensionless_when_allowed(tmp_path: Path) -> None:
    target = tmp_path / '.githooks' / 'pre-commit'
    target.parent.mkdir(parents=True)
    target.write_text('#!/usr/bin/env python\n', encoding='utf-8')

    assert scoped_batch_cache.can_cache_file_targets(
        tmp_path,
        ['.githooks/pre-commit'],
        suffixes={'.py', ''},
    )


def test_can_cache_file_targets_rejects_missing_or_wrong_suffix_targets(tmp_path: Path) -> None:
    target = tmp_path / 'pkg' / 'module.txt'
    target.parent.mkdir(parents=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')

    assert not scoped_batch_cache.can_cache_file_targets(
        tmp_path,
        ['pkg/missing.py'],
        suffixes={'.py'},
    )
    assert not scoped_batch_cache.can_cache_file_targets(
        tmp_path,
        ['pkg/module.txt'],
        suffixes={'.py'},
    )
