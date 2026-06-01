"""Tests for forbidden remote-branch audit CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.branch_promotion.cli.audit_forbidden_remote_branches as module
from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditEntry
from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditResult
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file
from tests._tooling_reporting_support import capture_emit_lines
from tests._tooling_reporting_support import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(
    branch_name: str,
    *,
    remote_name: str,
    branch_role: str,
) -> ForbiddenRemoteBranchAuditEntry:
    return ForbiddenRemoteBranchAuditEntry(
        remote_name=remote_name,
        remote_ref=f'refs/remotes/{remote_name}/{branch_name}',
        branch_name=branch_name,
        branch_head='deadbeef',
        branch_role=branch_role,
        issues=('demo issue',),
        recommended_delete_command=f'git push {remote_name} --delete {branch_name}',
    )


def _result(
    *entries: ForbiddenRemoteBranchAuditEntry,
    remote_name: object = None,
    scanned_remote_names: object = ('origin',),
    scanned_remote_ref_count: object = 0,
) -> ForbiddenRemoteBranchAuditResult:
    return ForbiddenRemoteBranchAuditResult(
        remote_name=remote_name,
        scanned_remote_names=tuple(scanned_remote_names),
        scanned_remote_ref_count=int(scanned_remote_ref_count),
        entries=tuple(entries),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_writes_json_report_and_emits_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'audit_forbidden_remote_branches',
        lambda *args, **kwargs: _result(
            _entry(
                'task/demo',
                remote_name='origin',
                branch_role='task',
            ),
            _entry(
                'integration/demo',
                remote_name='origin',
                branch_role='integration',
            ),
            remote_name='origin',
            scanned_remote_names=('origin',),
            scanned_remote_ref_count=4,
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            output_json_path='var/reports/forbidden-remote.json',
            remote_name=' origin ',
            strict=False,
        ),
        current_root=primary,
    )

    report_path = primary / 'var' / 'reports' / 'forbidden-remote.json'
    payload = load_json_mapping_file(report_path)

    assert code == 0
    assert payload['remote_name'] == 'origin'
    assert payload['scanned_remote_names'] == ['origin']
    assert payload['scanned_remote_ref_count'] == 4
    assert payload['summary'] == {
        'task': 1,
        'integration': 1,
        'total': 2,
    }
    assert payload['entries'][0]['branch_name'] == 'task/demo'
    assert payload['entries'][1]['branch_role'] == 'integration'
    assert messages == [
        f'Forbidden remote branch audit: scope=origin task=1 integration=1 total=2 report={report_path}'
    ]


def test_run_returns_non_zero_in_strict_mode_when_forbidden_refs_remain(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'audit_forbidden_remote_branches',
        lambda *args, **kwargs: _result(
            _entry(
                'task/demo',
                remote_name='origin',
                branch_role='task',
            ),
            remote_name=None,
            scanned_remote_names=('origin',),
            scanned_remote_ref_count=1,
        ),
    )
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            output_json_path='forbidden-remote.json',
            remote_name=None,
            strict=True,
        ),
        current_root=primary,
    )

    assert code == 1


def test_main_applies_config_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = {}
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.forbidden_remote]',
                'output_json_path = "var/configured.json"',
                'remote_name = "origin"',
                'strict = false',
            ]
        )
        + '\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_audit(current_root: Path, *, remote_name: str | None = None) -> object:
        calls['current_root'] = current_root
        calls['remote_name'] = remote_name
        return _result(remote_name=remote_name, scanned_remote_names=('origin',))

    monkeypatch.setattr(module, 'audit_forbidden_remote_branches', _fake_audit)
    silence_emit_lines(monkeypatch, module)

    code = module.main(['--config', str(config_path), '--config-section', 'tools.forbidden_remote'])

    assert code == 0
    assert calls == {
        'current_root': tmp_path,
        'remote_name': 'origin',
    }
    assert (tmp_path / 'var' / 'configured.json').is_file()


def test_main_preserves_explicit_cli_options_over_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.forbidden_remote]',
                'output_json_path = "var/configured.json"',
                'remote_name = "origin"',
            ]
        )
        + '\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_audit(current_root: Path, *, remote_name: str | None = None) -> object:
        calls['current_root'] = current_root
        calls['remote_name'] = remote_name
        return _result(remote_name=remote_name, scanned_remote_names=('upstream',))

    monkeypatch.setattr(module, 'audit_forbidden_remote_branches', _fake_audit)
    silence_emit_lines(monkeypatch, module)

    code = module.main(
        [
            '--config',
            str(config_path),
            '--config-section',
            'tools.forbidden_remote',
            '--output-json-path',
            'var/explicit.json',
            '--remote-name',
            'upstream',
        ]
    )

    assert code == 0
    assert calls == {
        'current_root': tmp_path,
        'remote_name': 'upstream',
    }
    assert (tmp_path / 'var' / 'explicit.json').is_file()
    assert not (tmp_path / 'var' / 'configured.json').exists()
