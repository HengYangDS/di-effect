"""Tests for scripts.git.audit_forbidden_remote_branches."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditEntry
from di_effect_tooling.repo.branch_promotion.remote_audit import ForbiddenRemoteBranchAuditResult
from scripts.git import audit_forbidden_remote_branches as module
from tests._json import load_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _entry(
    branch_name: str,
    *,
    remote_name: str,
    branch_role: str,
) -> ForbiddenRemoteBranchAuditEntry:
    return ForbiddenRemoteBranchAuditEntry(
        remote_name=remote_name,
        remote_ref='refs/remotes/{0}/{1}'.format(remote_name, branch_name),
        branch_name=branch_name,
        branch_head='deadbeef',
        branch_role=branch_role,
        issues=('demo issue',),
        recommended_delete_command='git push {0} --delete {1}'.format(remote_name, branch_name),
    )


def _result(
    *entries: ForbiddenRemoteBranchAuditEntry,
    remote_name=None,
    scanned_remote_names=('origin',),
    scanned_remote_ref_count=0,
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


def test_run_writes_json_report_and_emits_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    messages = []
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
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, raw_path: (Path(root) / str(raw_path)).resolve(),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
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
        'Forbidden remote branch audit: scope=origin task=1 integration=1 total=2 report={0}'.format(
            report_path
        )
    ]


def test_run_returns_non_zero_in_strict_mode_when_forbidden_refs_remain(
    monkeypatch,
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
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, raw_path: (Path(root) / str(raw_path)).resolve(),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            output_json_path='forbidden-remote.json',
            remote_name=None,
            strict=True,
        ),
        current_root=primary,
    )

    assert code == 1


<<<<<<< HEAD

||||||| cdf0a5b61
def test_run_applies_cli_options_before_dispatch(monkeypatch, tmp_path: Path) -> None:
=======
>>>>>>> dev
def test_run_prepares_cli_args_before_dispatch(monkeypatch, tmp_path: Path) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return SimpleNamespace(
            output_json_path=kwargs['output_json_path'],
            remote_name=kwargs['remote_name'],
            strict=kwargs['strict'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args, *, current_root):
        calls['run'] = (args, current_root)
        return 13

    monkeypatch.setattr(module, '_run', _fake_run)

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
    assert calls['ctx'] is ctx
    assert calls['run'][0].output_json_path == 'var/out.json'
    assert calls['run'][0].remote_name == 'origin'
    assert calls['run'][0].strict is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.audit'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run'][1] == tmp_path

def test_main_delegates_to_run_app(monkeypatch) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9
