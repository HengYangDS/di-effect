"""Tests for scripts.checks.check_agentic_workflow_summary_contract."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_agentic_workflow_summary_contract as module

# ============================================================================
# Helpers
# ============================================================================


def _valid_summary_payload() -> dict:
    """Return one valid workflow summary payload fixture."""
    return {
        'work_provider': 'gitlab',
        'work_provider_ready': True,
        'enforce_single_master_lock': True,
        'allow_adapter_work_provider': False,
        'steps': [],
        'work_provider_control_plane': {
            'single_master_provider': 'gitlab',
            'adapter_only': False,
            'authoritative_provider': True,
            'allowed_in_current_mode': True,
            'control_plane_locked': True,
            'violations': [],
        },
    }


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_accepts_valid_summary_payload(tmp_path: Path):
    summary = tmp_path / 'var' / 'evidence' / 'wf-1' / module.SUMMARY_FILENAME
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(json.dumps(_valid_summary_payload(), ensure_ascii=True), encoding='utf-8')

    issues, paths = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []
    assert paths == [summary]


def test_collect_issues_reports_missing_control_plane_payload(tmp_path: Path):
    summary = tmp_path / 'var' / 'evidence' / 'wf-2' / module.SUMMARY_FILENAME
    payload = _valid_summary_payload()
    payload.pop('work_provider_control_plane')
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(json.dumps(payload, ensure_ascii=True), encoding='utf-8')

    issues, _paths = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('work_provider_control_plane' in issue for issue in issues)


def test_collect_issues_reports_non_string_violation_items(tmp_path: Path):
    summary = tmp_path / 'var' / 'evidence' / 'wf-3' / module.SUMMARY_FILENAME
    payload = _valid_summary_payload()
    payload['work_provider_control_plane']['violations'] = ['error', 123]
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(json.dumps(payload, ensure_ascii=True), encoding='utf-8')

    issues, _paths = module._collect_issues(tmp_path)  # noqa: SLF001
    assert any('violations' in issue for issue in issues)


def test_collect_issues_returns_empty_when_no_summary_artifacts(tmp_path: Path):
    issues, paths = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []
    assert paths == []


def test_relative_path_falls_back_for_external_paths(tmp_path: Path):
    external = Path('/tmp/not-under-root/agentic-workflow-summary.json')
    resolved = module._relative_path(path=external, root=tmp_path)  # noqa: SLF001
    assert resolved == str(external)


def test_main_emits_failure_report(monkeypatch, tmp_path: Path, capsys):
    artifact = tmp_path / 'var' / 'evidence' / 'wf-9' / module.SUMMARY_FILENAME
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda root: (
            ['var/evidence/wf-9/agentic-workflow-summary.json: field "steps" must be an array.'],
            [artifact],
        ),
    )

    exit_code = module.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Agentic Workflow Summary Contract' in output
    assert 'Summary' in output
    assert 'Status' in output
    assert 'failed' in output
    assert 'Artifacts' in output
    assert 'Issues' in output
    assert 'field "steps" must be an array.' in output


def test_main_emits_skip_when_no_summary_artifacts(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: ([], []))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == [
        'Agentic workflow summary contract skipped: no artifacts found under var/evidence.'
    ]


def test_main_emits_success_when_summary_contract_is_clean(monkeypatch, tmp_path: Path):
    messages = []
    artifact = tmp_path / 'var' / 'evidence' / 'wf-1' / module.SUMMARY_FILENAME

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: ([], [artifact]))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Agentic workflow summary contract passed.']
