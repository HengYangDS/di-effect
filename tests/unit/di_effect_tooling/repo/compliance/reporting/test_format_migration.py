"""Tests for format-migration audit runtime."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.repo.compliance.reporting.format_migration as module
from tests._factories import capture_run_local_prepared_command
from tests._json import write_json_document_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file
from tests.unit.di_effect_tooling.support.reporting import capture_message_file_sink
from tests.unit.di_effect_tooling.support.reporting import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_normalize_path_filter_preserves_dot_prefixed_repo_roots(tmp_path: Path) -> None:
    assert module.normalize_path_filter('./.config/tooling/repo/owners.toml', tmp_path) == (
        '.config/tooling/repo/owners.toml'
    )


def test_normalize_path_filter_relativizes_absolute_paths_inside_repo(tmp_path: Path) -> None:
    path = tmp_path / '.config' / 'tooling' / 'repo' / 'owners.toml'
    path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(path, 'version = 1\n')

    assert module.normalize_path_filter(str(path), tmp_path) == '.config/tooling/repo/owners.toml'


def test_build_format_migration_report_applies_owner_mapping(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module, 'collect_json_allowlist_violations', lambda _root: ['packages/x.json']
    )
    monkeypatch.setattr(module, 'collect_json_violations', lambda _root: [])

    report = module.build_format_migration_report(
        tmp_path,
        path_filters=[],
        owner_filters=[],
        owner_entries=[('packages/**', ['core-team'])],
        owners_source='.config/tooling/repo/owners.toml',
        owner_source_issues=[],
    )

    assert report['owners_source'] == '.config/tooling/repo/owners.toml'
    assert report['counts_by_owner']['core-team'] == 1
    assert report['candidates'][0]['owners'] == ['core-team']


def test_write_format_migration_report_preserves_generated_at_when_checking(
    tmp_path: Path,
) -> None:
    output = tmp_path / 'var' / 'reports' / 'compliance' / 'format-migration-audit.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        output,
        {
            'generated_at': '2026-04-22T00:00:00Z',
            'total_candidates': 0,
        },
        indent=2,
        sort_keys=True,
    )
    messages, emit = capture_message_sink()

    code = module.write_format_migration_report(
        {
            'generated_at': '2026-04-23T00:00:00Z',
            'total_candidates': 0,
        },
        output,
        '-',
        check=True,
        root=tmp_path,
        emit=emit,
    )

    assert code == 0
    assert messages == ['Format migration audit is up to date.']


def test_run_reports_missing_owner_mapping_when_filtered(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    emitted, emit = capture_message_file_sink()

    monkeypatch.setattr(module, 'resolve_owner_entries', lambda _root: ([], None, []))
    code = module.run(
        TestNamespace(
            output=tmp_path / 'report.json',
            output_md='-',
            check=False,
            paths=[],
            owners=['core-team'],
        ),
        root=tmp_path,
        emit=emit,
    )

    assert code == 2
    assert emitted == [(module.OWNER_MAPPING_UNAVAILABLE_MESSAGE, sys.stderr)]


def test_command_dispatches_through_local_prepared_command(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(captured, return_code=0),
    )

    result = CliRunner().invoke(
        module.app,
        ['--check', '--path', 'packages', '--owner', 'core-team'],
    )

    assert result.exit_code == 0
    assert captured['command_locals']['check'] is True
    assert captured['command_locals']['paths'] == ['packages']
    assert captured['command_locals']['owners'] == ['core-team']
    assert captured['kwargs']['runner'] is module.run
    assert captured['kwargs']['overrides'] == {
        'paths': ['packages'],
        'owners': ['core-team'],
    }
