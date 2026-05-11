"""Tests for forbidden remote-branch audit CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.branch_promotion.cli.audit_forbidden_remote_branches as module
from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditEntry
from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditResult
from tests._factories import capture_run_local_prepared_command
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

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


def test_run_delegates_to_run_local_prepared_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(calls, return_code=13, payload_key='locals'),
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    code = module.run(
        ctx=ctx,
        output_json_path='var/out.json',
        remote_name='origin',
        strict=True,
        config_path='config.toml',
        config_section='tools.audit',
        log_json=True,
    )

    assert code == 13
    assert calls['locals']['ctx'] is ctx
    assert calls['locals']['output_json_path'] == 'var/out.json'
    assert calls['locals']['remote_name'] == 'origin'
    assert calls['locals']['strict'] is True
    assert calls['locals']['config_path'] == 'config.toml'
    assert calls['locals']['config_section'] == 'tools.audit'
    assert calls['locals']['log_json'] is True
    assert calls['kwargs']['runner'] is module._run
    assert calls['kwargs']['runner_kwargs'] == {'current_root': tmp_path}
