"""Tests for private symbol access boundary helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.symbol_access as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace
from tests._policy_check_cli_reporting_support import capture_lines

# ============================================================================
# Tests
# ============================================================================


def test_collect_private_symbol_access_issues_flags_external_alias_attribute(
    tmp_path: Path,
) -> None:
    importer_root = tmp_path / 'packages' / 'importer' / 'src' / 'importer'
    other_root = tmp_path / 'packages' / 'other' / 'src' / 'other'
    target = importer_root / 'consumer.py'
    write_text_fixture(target, 'import other as other_module\nother_module._private()\n')
    other_root.mkdir(parents=True)

    issues = module._collect_private_symbol_access_issues(  # noqa: SLF001
        tmp_path,
        {'importer': importer_root, 'other': other_root},
        [target],
    )

    assert issues == [
        'packages/importer/src/importer/consumer.py:2: private symbol access from other: _private'
    ]


def test_collect_private_symbol_access_issues_ignores_same_package_private_attribute(
    tmp_path: Path,
) -> None:
    package_root = tmp_path / 'packages' / 'sample' / 'src' / 'sample'
    target = package_root / 'consumer.py'
    write_text_fixture(target, 'import sample as sample_module\nsample_module._private()\n')

    issues = module._collect_private_symbol_access_issues(  # noqa: SLF001
        tmp_path,
        {'sample': package_root},
        [target],
    )

    assert issues == []


def test_collect_private_symbol_access_issues_ignores_missing_targets(tmp_path: Path) -> None:
    package_root = tmp_path / 'packages' / 'sample' / 'src' / 'sample'
    package_root.mkdir(parents=True)
    missing_target = package_root / 'deleted.py'

    issues = module._collect_private_symbol_access_issues(  # noqa: SLF001
        tmp_path,
        {'sample': package_root},
        [missing_target],
    )

    assert issues == []


def test_collect_private_symbol_access_issues_skips_files_without_private_attr_token(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package_root = tmp_path / 'packages' / 'sample' / 'src' / 'sample'
    target = package_root / 'consumer.py'
    write_text_fixture(target, 'import other as other_module\nother_module.public()\n')

    def _unexpected_parse(_text: str) -> object:
        raise AssertionError('AST parse should be skipped when no private attr token exists')

    monkeypatch.setattr(module.ast, 'parse', _unexpected_parse)

    issues = module._collect_private_symbol_access_issues(  # noqa: SLF001
        tmp_path,
        {'sample': package_root},
        [target],
    )

    assert issues == []


def test_compute_private_symbol_access_fingerprint_tracks_full_scope_files(
    tmp_path: Path,
) -> None:
    package_root = tmp_path / 'packages' / 'sample' / 'src' / 'sample'
    target = package_root / 'consumer.py'
    write_text_fixture(target, 'value = 1\n')

    first = module.compute_private_symbol_access_fingerprint(
        tmp_path,
        package_roots={'sample': package_root},
    )
    second = module.compute_private_symbol_access_fingerprint(
        tmp_path,
        package_roots={'sample': package_root},
    )

    assert first
    assert first == second
    assert (
        module.compute_private_symbol_access_fingerprint(
            tmp_path,
            package_roots={'sample': package_root},
            changed_only=True,
        )
        is None
    )

    os.utime(target, (target.stat().st_atime + 10, target.stat().st_mtime + 10))

    assert (
        module.compute_private_symbol_access_fingerprint(
            tmp_path,
            package_roots={'sample': package_root},
        )
        == first
    )

    target.write_text('value = 2\n', encoding='utf-8')

    assert (
        module.compute_private_symbol_access_fingerprint(
            tmp_path,
            package_roots={'sample': package_root},
        )
        != first
    )


def test_run_skips_full_scope_private_symbol_access_on_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    package_root = tmp_path / 'packages' / 'sample' / 'src' / 'sample'
    target = package_root / 'consumer.py'
    write_text_fixture(target, 'value = 1\n')
    fingerprint = module.compute_private_symbol_access_fingerprint(
        tmp_path,
        package_roots={'sample': package_root},
    )
    cache_path = tmp_path / module.DEFAULT_CACHE_PATH
    write_json_document(
        cache_path,
        {
            'version': module.CACHE_VERSION,
            'entries': {module.CACHE_KEY: {'fingerprint': fingerprint}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_emit_check_error',
        lambda _title, *, root: [TestNamespace(module_name='sample', module_path=package_root)],
    )
    monkeypatch.setattr(
        module,
        '_collect_private_symbol_access_issues',
        lambda *_args, **_kwargs: pytest.fail('cache hit should skip AST scanning'),
    )  # noqa: SLF001
    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setenv(module.CACHE_PATH_ENV, str(cache_path))

    code = module._run_private_symbol_access_check(  # noqa: SLF001
        TestNamespace(changed_only=False, base=None, head=None)
    )

    assert code == 0
    assert messages == ['Private symbol access skipped: cache hit.']


def test_main_parses_cyclopts_changed_scope_options(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []

    def _fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', _fake_run)

    exit_code = module.main(['--changed-only', '--base', 'origin/dev', '--head', 'HEAD'])

    assert exit_code == 0
    assert len(captured) == 1
    args = captured[0]
    assert args.changed_only is True
    assert args.base == 'origin/dev'
    assert args.head == 'HEAD'
