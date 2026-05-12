"""Tests for compliance report source collectors."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.compliance.reporting.sources as module
import di_effect_tooling.workflow.opportunity.reporting as reporting_module
from tests._json import write_json_document_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_build_compliance_report_uses_package_owned_schema_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    expected_schema_report = {'templates': [{'path': 'sample.toml', 'status': 'ok'}]}

    monkeypatch.setattr(reporting_module, 'utc_now', lambda: '2026-04-08T00:00:00Z')
    monkeypatch.setattr(module, '_collect_format_selection', lambda root: {'json_total': 1})
    monkeypatch.setattr(module, '_collect_command_literals', lambda root: {'scope_total': 2})
    monkeypatch.setattr(
        module,
        'collect_resource_registry_status',
        lambda root: {'resource_count': 3},
    )
    monkeypatch.setattr(module, 'collect_ir_runtime_status', lambda root: {'runtime_exists': True})

    calls = []

    def _fake_schema_report(root: object) -> object:
        calls.append(root)
        return expected_schema_report

    monkeypatch.setattr(module, 'build_format_template_schema_report', _fake_schema_report)

    report = module.build_compliance_report(tmp_path)

    assert calls == [tmp_path]
    assert report == {
        'generated_at': '2026-04-08T00:00:00Z',
        'format_selection': {'json_total': 1},
        'format_template_schema': expected_schema_report,
        'command_literals': {'scope_total': 2},
        'resource_registry': {'resource_count': 3},
        'ir_runtime': {'runtime_exists': True},
    }


def test_collect_command_literals_uses_success_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    paths = (tmp_path / 'docs' / 'guide.md', tmp_path / 'README.md')

    def _unexpected_scan(root: object, **kwargs: object) -> object:
        raise AssertionError('command literal scan should not run on cache hit')

    monkeypatch.setattr(
        module.command_literals_surface,
        'compute_command_literal_fingerprint',
        lambda root: 'fingerprint',
    )
    monkeypatch.setattr(
        module.command_literals_surface,
        'resolve_command_literal_scope_paths',
        lambda root, **kwargs: (paths, None),
    )
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda path, expected_version: {
            module.command_literals_surface.CACHE_KEY: {'fingerprint': 'fingerprint'}
        },
    )
    monkeypatch.setattr(module, 'collect_command_literal_check_result', _unexpected_scan)

    assert module._collect_command_literals(tmp_path) == {
        'scope_total': 2,
        'violations': [],
    }


def test_collect_command_literals_falls_back_on_cache_miss(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    result = TestNamespace(scope_paths=(tmp_path / 'README.md',), issues=('issue',))

    monkeypatch.setattr(
        module.command_literals_surface,
        'compute_command_literal_fingerprint',
        lambda root: 'fingerprint',
    )
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda path, expected_version: {
            module.command_literals_surface.CACHE_KEY: {'fingerprint': 'stale'}
        },
    )
    monkeypatch.setattr(
        module,
        'collect_command_literal_check_result',
        lambda root, **kwargs: result,
    )

    assert module._collect_command_literals(tmp_path) == {
        'scope_total': 1,
        'violations': ['issue'],
    }


def test_compute_compliance_report_repo_state_uses_globbed_state(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    class FakeRepoStateScope:
        def __init__(self, *, path_globs: object, static_paths: object) -> None:
            captured['path_globs'] = path_globs
            captured['static_paths'] = static_paths

        def compute(self, root: Path, *, env: object = None) -> object:
            captured['root'] = root
            captured['env'] = env
            return {'head': 'abc', 'dirty': 'def'}

    monkeypatch.setattr(module, 'RepoStateScope', FakeRepoStateScope)

    result = module.compute_compliance_report_repo_state(tmp_path, env={'CACHE': '1'})

    assert result == {'head': 'abc', 'dirty': 'def'}
    assert captured['root'] == tmp_path
    assert 'var/templates/format/*.toml' in captured['path_globs']
    assert any(
        str(path).endswith('resources/registry/resources.json') for path in captured['static_paths']
    )
    assert captured['env'] == {'CACHE': '1'}


def test_collect_format_selection_excludes_runtime_artifact_json(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source_json = tmp_path / 'docs' / 'metadata.json'
    runtime_json = tmp_path / 'var' / 'reports' / 'generated.json'
    source_json.parent.mkdir(parents=True)
    runtime_json.parent.mkdir(parents=True)
    source_json.write_text('{}\n', encoding='utf-8')
    runtime_json.write_text('{}\n', encoding='utf-8')

    monkeypatch.setattr(
        module,
        'git_ls_files',
        lambda *args, **kwargs: [source_json, runtime_json],
    )
    monkeypatch.setattr(module, 'collect_json_allowlist_violations', lambda root: [])
    monkeypatch.setattr(module, 'collect_json_violations', lambda root: {})
    monkeypatch.setattr(module, 'collect_extension_violations', lambda root: [])
    monkeypatch.setattr(
        module,
        'build_format_exception_report',
        lambda root: {'entries': [], 'expired': [], 'issues': []},
    )

    assert module._collect_format_selection(tmp_path)['json_total'] == 1


def test_write_compliance_report_preserves_nested_generated_at_when_checking(
    tmp_path: Path,
) -> None:
    output = tmp_path / 'var' / 'reports' / 'compliance.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        output,
        {
            'generated_at': '2026-04-01T00:00:00Z',
            'format_template_schema': {'generated_at': '2026-04-01T00:00:00Z'},
        },
        indent=2,
        sort_keys=True,
    )
    report = {
        'generated_at': '2026-04-19T00:00:00Z',
        'format_template_schema': {'generated_at': '2026-04-19T00:00:00Z'},
    }
    messages, emit = capture_message_sink()

    code = module.write_compliance_report(
        report,
        output,
        check=True,
        root=tmp_path,
        emit=emit,
    )

    assert code == 0
    assert messages == ['Compliance report is up to date.']


def test_write_compliance_report_emits_canonical_command_when_out_of_date(
    tmp_path: Path,
) -> None:
    output = tmp_path / 'var' / 'reports' / 'compliance.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        output,
        {
            'generated_at': '2026-04-01T00:00:00Z',
            'format_template_schema': {'generated_at': '2026-04-01T00:00:00Z'},
        },
        indent=2,
        sort_keys=True,
    )
    report = {
        'generated_at': '2026-04-19T00:00:00Z',
        'format_template_schema': {
            'generated_at': '2026-04-19T00:00:00Z',
            'templates': [{'path': 'sample.toml'}],
        },
    }
    messages, emit = capture_message_sink()

    code = module.write_compliance_report(
        report,
        output,
        check=True,
        root=tmp_path,
        emit=emit,
    )

    assert code == 1
    assert messages == [
        'Compliance report is out of date. Run di-effect repo governance report compliance.'
    ]
